import logging

import httpx

from integrations.common.background import run_in_background
from integrations.common.errors import IntegrationError, PermanentError, TransientError
from integrations.common.retry_policy import RetryPolicy
from integrations.webhooks.interface import IWebhookGateway
from integrations.webhooks.models import WebhookNotification
from integrations.webhooks.repository import WebhookRepository

logger = logging.getLogger(__name__)

TRANSIENT_STATUS_CODES = [408, 429]


class WebhookService(IWebhookGateway):
    def __init__(
        self,
        repository: WebhookRepository,
        retry_policy: RetryPolicy,
        target_urls: list[str],
        timeout: float,
    ):
        self.repository = repository
        self.retry_policy = retry_policy
        self.target_urls = target_urls
        self.timeout = timeout

    def dispatch_webhook(self, event_type: str, payload: dict) -> None:
        if len(self.target_urls) == 0:
            logger.info("No webhook URLs configured, skipping '%s'", event_type)
            return
        for url in self.target_urls:
            run_in_background(self._deliver, event_type, payload, url)

    def _deliver(self, event_type: str, payload: dict, url: str) -> None:
        notification = WebhookNotification(
            event_type=event_type, payload_json=payload, target_url=url
        )
        webhook_id = self.repository.save_notification(notification)
        body = {"webhook_id": webhook_id, "event_type": event_type, "payload": payload}
        attempts = []
        try:
            self.retry_policy.execute(self._post, url, body, attempts)
        except IntegrationError as error:
            retry_count = len(attempts) - 1
            self.repository.update_status(webhook_id, "FAILED", retry_count, str(error))
            logger.error("Webhook '%s' to %s failed: %s", event_type, url, error)
            return

        retry_count = len(attempts) - 1
        self.repository.update_status(webhook_id, "SENT", retry_count, None)
        logger.info("Webhook '%s' sent to %s", event_type, url)

    def _post(self, url: str, body: dict, attempts: list) -> None:
        attempts.append(url)
        try:
            response = httpx.post(url, json=body, timeout=self.timeout)
        except httpx.TransportError as error:
            raise TransientError(f"Webhook connection error: {error}")

        if response.is_success:
            return

        status = response.status_code
        if status >= 500 or status in TRANSIENT_STATUS_CODES:
            raise TransientError(f"Webhook temporary error: HTTP {status}")
        raise PermanentError(f"Webhook rejected: HTTP {status}")
