import httpx

from integrations import config
from integrations.calendar.clients.base import ICalendarProvider
from integrations.common.errors import (
    EventNotFoundError,
    PermanentError,
    TransientError,
)
from integrations.common.models import EventData

EVENTS_URL = "https://www.googleapis.com/calendar/v3/calendars/primary/events"


class GoogleCalendarClient(ICalendarProvider):
    def create_event(self, access_token: str, event: EventData) -> str:
        body = self.build_body(event)
        response = self.send_request("POST", EVENTS_URL, access_token, body)
        return response.json()["id"]

    def update_event(
        self, access_token: str, external_event_id: str, event: EventData
    ) -> None:
        body = self.build_body(event)
        url = f"{EVENTS_URL}/{external_event_id}"
        response = self.send_request("PATCH", url, access_token, body)
        if response.json()["status"] == "cancelled":
            raise EventNotFoundError(f"Google Calendar event was deleted: {url}")

    def delete_event(self, access_token: str, external_event_id: str) -> None:
        url = f"{EVENTS_URL}/{external_event_id}"
        try:
            self.send_request("DELETE", url, access_token, None)
        except EventNotFoundError:
            pass

    def build_body(self, event: EventData) -> dict:
        event_link = f"{config.FRONTEND_BASE_URL}/event/{event.event_id}"
        description = event_link
        if event.description is not None:
            description = event.description + "\n\n" + event_link

        return {
            "summary": event.title,
            "description": description,
            "location": event.location_name,
            "start": {
                "dateTime": event.start_timestamp.isoformat(),
                "timeZone": "UTC",
            },
            "end": {
                "dateTime": event.end_timestamp.isoformat(),
                "timeZone": "UTC",
            },
        }

    def send_request(
        self, method: str, url: str, access_token: str, body: dict | None
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {access_token}"}
        try:
            response = httpx.request(
                method,
                url,
                json=body,
                headers=headers,
                timeout=config.HTTP_TIMEOUT_SECONDS,
            )
        except httpx.TransportError as error:
            raise TransientError(f"Google Calendar connection error: {error}")

        if response.is_success:
            return response

        if response.status_code == 404 or response.status_code == 410:
            raise EventNotFoundError(f"Google Calendar event not found: {url}")

        if response.status_code == 429 or response.status_code >= 500:
            raise TransientError(
                f"Google Calendar temporary error: HTTP {response.status_code}"
            )

        if response.status_code == 403 and "rateLimitExceeded" in response.text:
            raise TransientError("Google Calendar rate limit exceeded")

        raise PermanentError(
            f"Google Calendar error: HTTP {response.status_code} {response.text}"
        )
