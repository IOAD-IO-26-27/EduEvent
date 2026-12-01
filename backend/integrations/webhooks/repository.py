from integrations.common.db import SessionLocal
from integrations.webhooks.models import WebhookNotification


class WebhookRepository:
    def save_notification(self, notification: WebhookNotification) -> int:
        with SessionLocal() as session:
            session.add(notification)
            session.commit()
            return notification.webhook_id

    def update_status(
        self, webhook_id: int, status: str, retry_count: int, last_error: str | None
    ) -> None:
        with SessionLocal() as session:
            notification = session.get(WebhookNotification, webhook_id)
            notification.status = status
            notification.retry_count = retry_count
            notification.last_error = last_error
            session.commit()
