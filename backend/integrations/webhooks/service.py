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
        attempts = 0

        def send_once():
            nonlocal attempts
            attempts += 1
            self._post(url, body)

        try:
            self.retry_policy.execute(send_once)
        except IntegrationError as error:
            self.repository.update_status(
                webhook_id, "FAILED", attempts - 1, str(error)
            )
            logger.error("Webhook '%s' to %s failed: %s", event_type, url, error)
            return

        self.repository.update_status(webhook_id, "SENT", attempts - 1, None)
        logger.info("Webhook '%s' sent to %s", event_type, url)

    def _post(self, url: str, body: dict) -> None:
        try:
            response = httpx.post(url, json=body, timeout=self.timeout)
        except httpx.TransportError as error:
            raise TransientError(f"Webhook connection error: {error}") from error

        if response.is_success:
            return
        if (
            response.status_code >= 500
            or response.status_code in TRANSIENT_STATUS_CODES
        ):
            raise TransientError(
                f"Webhook temporary error: HTTP {response.status_code}"
            )
        raise PermanentError(f"Webhook rejected: HTTP {response.status_code}")
