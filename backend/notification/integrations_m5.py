from dataclasses import dataclass
from datetime import datetime, timezone
import html
import logging
from typing import Any

from notification.interfaces import EventData, IMailGateway, IWebhookGateway

logger = logging.getLogger(__name__)


@dataclass
class _FallbackM5EventData:
    """Struktura zgodna z integrations.common.models.EventData (Moduł 5)."""

    eventId: int
    title: str
    description: str | None
    startTimestamp: datetime
    endTimestamp: datetime
    locationName: str | None


class LoggingMailGateway:
    """Fallback IMailGateway używany, gdy pakiet `integrations` (M5) nie jest jeszcze zmergowany."""

    def sendEmail(self, recipient: str, subject: str, bodyHtml: str) -> None:
        logger.info(
            "Fallback IMailGateway.sendEmail -> recipient=%s, subject=%r.",
            recipient,
            subject,
        )

    def sendCalendarInviteEmail(
        self,
        recipient: str,
        subject: str,
        bodyHtml: str,
        event: Any,
    ) -> None:
        logger.info(
            "Fallback IMailGateway.sendCalendarInviteEmail -> recipient=%s, subject=%r, eventId=%s.",
            recipient,
            subject,
            getattr(event, "eventId", None),
        )


class LoggingWebhookGateway:
    """Fallback IWebhookGateway używany, gdy pakiet `integrations` (M5) nie jest jeszcze zmergowany."""

    def dispatchWebhook(self, eventType: str, payload: dict[str, Any]) -> None:
        logger.info(
            "Fallback IWebhookGateway.dispatchWebhook -> eventType=%s, payload=%s.",
            eventType,
            payload,
        )


def _to_utc_datetime(value: datetime | int) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    return datetime.fromtimestamp(value, tz=timezone.utc)


def to_m5_event_data(event_data: EventData) -> Any:
    """Konwertuje EventData z Modułu 7 na integrations.common.models.EventData z Modułu 5."""
    if event_data.start_timestamp is None or event_data.end_timestamp is None:
        raise ValueError(
            "EventData requires both start_timestamp and end_timestamp for calendar invite."
        )

    start_dt = _to_utc_datetime(event_data.start_timestamp)
    end_dt = _to_utc_datetime(event_data.end_timestamp)

    try:
        from integrations.common.models import EventData as M5EventData

        return M5EventData(
            eventId=event_data.event_id,
            title=event_data.title,
            description=event_data.description,
            startTimestamp=start_dt,
            endTimestamp=end_dt,
            locationName=event_data.location_name,
        )
    except ImportError:
        return _FallbackM5EventData(
            eventId=event_data.event_id,
            title=event_data.title,
            description=event_data.description,
            startTimestamp=start_dt,
            endTimestamp=end_dt,
            locationName=event_data.location_name,
        )


def build_notification_html(subject: str, body: str) -> str:
    """Buduje prostą, bezpieczną treść HTML (`bodyHtml`) dla IMailGateway Modułu 5."""
    safe_subject = html.escape(subject)
    safe_body = html.escape(body)
    return f"<h2>{safe_subject}</h2><p>{safe_body}</p>"


def load_module5_gateways() -> tuple[IMailGateway, IWebhookGateway]:
    """Automatycznie ładuje singletony Modułu 5 (mailGateway, webhookGateway) lub fallback."""
    try:
        from integrations.dependencies import mailGateway, webhookGateway

        logger.info(
            "Connected Module 7 to Module 5 gateways (integrations.dependencies)."
        )
        return mailGateway, webhookGateway
    except ImportError:
        logger.info(
            "Module 5 package `integrations` not found on this branch; using fallback gateways."
        )
        return LoggingMailGateway(), LoggingWebhookGateway()
