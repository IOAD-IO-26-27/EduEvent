from dataclasses import dataclass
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
    start_timestamp: int | None = None
    end_timestamp: int | None = None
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
    """Interfejs Modułu 5 do delegowania fizycznej wysyłki wiadomości e-mail (SMTP / .ics)."""

    def send_email(
        self,
        user_ids: list[int],
        subject: str,
        body: str,
        event_data: EventData | None = None,
    ) -> None: ...


class IWebhookGateway(Protocol):
    """Interfejs Modułu 5 do delegowania wywołań zewnętrznych webhooków."""

    def trigger_webhook(
        self,
        event_type: str,
        payload: dict[str, Any],
    ) -> None: ...
