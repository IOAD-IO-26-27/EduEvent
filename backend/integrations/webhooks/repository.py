from integrations.common.db import SessionLocal
from integrations.webhooks.models import WebhookNotification


class WebhookRepository:
    def saveNotification(self, notification: WebhookNotification) -> int:
        with SessionLocal() as session:
            session.add(notification)
            session.commit()
            return notification.webhookId

    def updateStatus(
        self, webhookId: int, status: str, retryCount: int, lastError: str | None
    ) -> None:
        with SessionLocal() as session:
            notification = session.get(WebhookNotification, webhookId)
            notification.status = status
            notification.retryCount = retryCount
            notification.lastError = lastError
            session.commit()
