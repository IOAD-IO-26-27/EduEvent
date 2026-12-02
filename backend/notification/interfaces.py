from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol


@dataclass(frozen=True)
class CurrentUser:
    """Reprezentacja uwierzytelnionego użytkownika przekazywana z Modułu 3."""

    id: int
    email: str | None = None
    username: str | None = None


@dataclass(frozen=True)
class EventData:
    """Dane wydarzenia przekazywane do Modułu 5 (np. do wygenerowania załącznika .ics)."""

    event_id: int
    title: str
    description: str | None = None
    start_timestamp: datetime | int | None = None
    end_timestamp: datetime | int | None = None
    location_name: str | None = None


class IPermissions(Protocol):
    """Interfejs Modułu 3 odpowiedzialny za weryfikację tokenu JWT (Authorization: Bearer)."""

    def get_current_user(self, token: str) -> CurrentUser: ...


class INotifTrigger(Protocol):
    """Interfejs wewnętrzny wystawiany przez Moduł 7 dla Modułu 4 (Zarządzanie wydarzeniami)."""

    def handle_event_trigger(
        self,
        event_id: int,
        trigger_type: str,
        recipient_user_ids: list[int] | None = None,
        event_data: EventData | None = None,
    ) -> None: ...


class IMailGateway(Protocol):
    """Kontrakt Modułu 5 (integrations.mail.interface.IMailGateway)."""

    def sendEmail(self, recipient: str, subject: str, bodyHtml: str) -> None: ...

    def sendCalendarInviteEmail(
        self,
        recipient: str,
        subject: str,
        bodyHtml: str,
        event: Any,
    ) -> None: ...


class IWebhookGateway(Protocol):
    """Kontrakt Modułu 5 (integrations.webhooks.interface.IWebhookGateway)."""

    def dispatchWebhook(self, eventType: str, payload: dict[str, Any]) -> None: ...
