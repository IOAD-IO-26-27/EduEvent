import logging

from integrations.webhooks.interface import IWebhookGateway

logger = logging.getLogger(__name__)


class WebhookService(IWebhookGateway):
    def dispatch_webhook(self, event_type: str, payload: dict) -> None:
        logger.info(
            "dispatch_webhook(event_type=%s) - jeszcze niezaimplementowane", event_type
        )
