import logging

import httpx

from integrations.common.background import runInBackground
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
        retryPolicy: RetryPolicy,
        targetUrls: list[str],
        timeout: float,
    ):
        self.repository = repository
        self.retryPolicy = retryPolicy
        self.targetUrls = targetUrls
        self.timeout = timeout

    def dispatchWebhook(self, eventType: str, payload: dict) -> None:
        if len(self.targetUrls) == 0:
            logger.info("No webhook URLs configured, skipping '%s'", eventType)
            return
        for url in self.targetUrls:
            runInBackground(self._deliver, eventType, payload, url)

    def _deliver(self, eventType: str, payload: dict, url: str) -> None:
        notification = WebhookNotification(
            eventType=eventType, payloadJson=payload, targetUrl=url
        )
        webhookId = self.repository.saveNotification(notification)
        body = {"webhookId": webhookId, "eventType": eventType, "payload": payload}
        attempts = []
        try:
            self.retryPolicy.execute(self._post, url, body, attempts)
        except IntegrationError as error:
            retryCount = len(attempts) - 1
            self.repository.updateStatus(webhookId, "FAILED", retryCount, str(error))
            logger.error("Webhook '%s' to %s failed: %s", eventType, url, error)
            return

        retryCount = len(attempts) - 1
        self.repository.updateStatus(webhookId, "SENT", retryCount, None)
        logger.info("Webhook '%s' sent to %s", eventType, url)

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
