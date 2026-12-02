from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
import json
import logging
from typing import Any

from notification.integrations_m5 import build_notification_html, to_m5_event_data
from notification.interfaces import (
    EventData,
    IMailGateway,
    INotifTrigger,
    IWebhookGateway,
)
from notification.repository import NotificationRepository
from notification.vapid import SubscriptionExpiredError, send_web_push_notification

logger = logging.getLogger(__name__)

PushSender = Callable[[dict[str, Any], str], Any]


class DispatcherService(INotifTrigger):
    """Centralny dystrybutor zdarzeń powiadomień (oddziela decyzję od transportu)."""

    def __init__(
        self,
        repository: NotificationRepository,
        mail_gateway: IMailGateway,
        webhook_gateway: IWebhookGateway,
        push_sender: PushSender | None = None,
    ) -> None:
        self.repository = repository
        self.mail_gateway = mail_gateway
        self.webhook_gateway = webhook_gateway
        self.push_sender: PushSender = (
            push_sender if push_sender is not None else send_web_push_notification
        )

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
        if not subscriptions:
            return

        expired: list[tuple[int, str]] = []

        def _dispatch_one(sub: dict[str, Any]) -> None:
            try:
                self.push_sender(sub, payload)
            except SubscriptionExpiredError:
                expired.append((sub["user_id"], sub["endpoint"]))
            except Exception as exc:
                logger.error(
                    "Unexpected Web Push error for endpoint=%s: %s",
                    sub.get("endpoint"),
                    exc,
                )

        if len(subscriptions) == 1:
            _dispatch_one(subscriptions[0])
        else:
            with ThreadPoolExecutor(max_workers=min(8, len(subscriptions))) as executor:
                list(executor.map(_dispatch_one, subscriptions))

        if expired:
            try:
                for uid, endpoint in expired:
                    self.repository.delete_push_subscription(
                        user_id=uid, endpoint=endpoint
                    )
                self.repository.commit()
            except Exception:
                self.repository.rollback()
                logger.exception("Failed to remove expired push subscriptions.")

    def _delegate_email_if_enabled(
        self,
        user_ids: list[int],
        subject: str,
        body: str,
        event_data: EventData | None = None,
    ) -> None:
        recipient_emails = self.repository.get_opted_in_user_emails(user_ids)
        if not recipient_emails:
            return

        body_html = build_notification_html(subject=subject, body=body)
        has_calendar_window = (
            event_data is not None
            and event_data.start_timestamp is not None
            and event_data.end_timestamp is not None
        )

        if has_calendar_window and event_data is not None:
            m5_event = to_m5_event_data(event_data)
            for email in recipient_emails:
                self.mail_gateway.sendCalendarInviteEmail(
                    recipient=email,
                    subject=subject,
                    bodyHtml=body_html,
                    event=m5_event,
                )
            return

        for email in recipient_emails:
            self.mail_gateway.sendEmail(
                recipient=email,
                subject=subject,
                bodyHtml=body_html,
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
        self.webhook_gateway.dispatchWebhook(eventType=trigger_type, payload=payload)

    @staticmethod
    def _build_message(
        event_id: int,
        trigger_type: str,
        event_data: EventData | None = None,
    ) -> tuple[str, str]:
        event_title = event_data.title if event_data is not None else f"#{event_id}"
        return (
            f"Aktualizacja wydarzenia: {event_title}",
            f"Zdarzenie systemowe ({trigger_type}) dla wydarzenia {event_title}.",
        )
