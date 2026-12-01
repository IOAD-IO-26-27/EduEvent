import json
import logging
from typing import Any

from notification.interfaces import (
    EventData,
    IMailGateway,
    INotifTrigger,
    IWebhookGateway,
)
from notification.repository import NotificationRepository

logger = logging.getLogger(__name__)


class DispatcherService(INotifTrigger):
    """Centralny dystrybutor zdarzeń powiadomień (oddziela decyzję od transportu)."""

    def __init__(
        self,
        repository: NotificationRepository,
        mail_gateway: IMailGateway,
        webhook_gateway: IWebhookGateway,
    ) -> None:
        self.repository = repository
        self.mail_gateway = mail_gateway
        self.webhook_gateway = webhook_gateway

    def handle_event_trigger(
        self,
        event_id: int,
        trigger_type: str,
        recipient_user_ids: list[int] | None = None,
        event_data: EventData | None = None,
    ) -> None:
        registered_user_ids = self.repository.filter_registered_user_ids(
            recipient_user_ids or []
        )

        title, detail = self._build_message(
            event_id=event_id,
            trigger_type=trigger_type,
            event_data=event_data,
        )

        if registered_user_ids:
            self._create_in_app_notification(
                user_ids=registered_user_ids, title=title, detail=detail
            )
            payload = json.dumps(
                {
                    "eventId": event_id,
                    "triggerType": trigger_type,
                    "title": title,
                    "body": detail,
                }
            )
            self._send_web_push(user_ids=registered_user_ids, payload=payload)
            self._delegate_email_if_enabled(
                user_ids=registered_user_ids,
                subject=title,
                body=detail,
                event_data=event_data,
            )

        self._delegate_webhook(
            event_id=event_id,
            trigger_type=trigger_type,
            event_data=event_data,
        )

    def _create_in_app_notification(
        self, user_ids: list[int], title: str, detail: str
    ) -> None:
        try:
            self.repository.create_notification_for_users(
                user_ids=user_ids, title=title, detail=detail
            )
            self.repository.commit()
        except Exception:
            self.repository.rollback()
            raise

    def _send_web_push(self, user_ids: list[int], payload: str) -> None:
        subscriptions = self.repository.get_push_subscriptions_by_user_ids(
            user_ids=user_ids
        )
        logger.info(
            "Prepared Web Push dispatch for %d active subscriptions (payload=%s).",
            len(subscriptions),
            payload,
        )

    def _delegate_email_if_enabled(
        self,
        user_ids: list[int],
        subject: str,
        body: str,
        event_data: EventData | None = None,
    ) -> None:
        opted_in_users = self.repository.get_users_with_email_enabled(user_ids)
        if not opted_in_users:
            return
        self.mail_gateway.send_email(
            user_ids=opted_in_users,
            subject=subject,
            body=body,
            event_data=event_data,
        )

    def _delegate_webhook(
        self,
        event_id: int,
        trigger_type: str,
        event_data: EventData | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "eventId": event_id,
            "triggerType": trigger_type,
        }
        if event_data is not None:
            payload["title"] = event_data.title
        self.webhook_gateway.trigger_webhook(
            event_type=trigger_type, payload=payload
        )

    @staticmethod
    def _build_message(
        event_id: int,
        trigger_type: str,
        event_data: EventData | None = None,
    ) -> tuple[str, str]:
        event_title = (
            event_data.title if event_data is not None else f"#{event_id}"
        )
        return (
            f"Aktualizacja wydarzenia: {event_title}",
            f"Zdarzenie systemowe ({trigger_type}) dla wydarzenia {event_title}.",
        )
