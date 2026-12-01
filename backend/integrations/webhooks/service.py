import logging

from integrations.webhooks.interface import IWebhookGateway

logger = logging.getLogger(__name__)


class WebhookService(IWebhookGateway):
    def dispatch_webhook(self, event_type: str, payload: dict) -> None:
        logger.info(
            f"dispatch_webhook event_type={event_type} - jeszcze niezaimplementowane"
        )
