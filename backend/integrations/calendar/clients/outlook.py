from datetime import datetime, timezone

import httpx

from integrations import config
from integrations.calendar.clients.base import ICalendarProvider
from integrations.common.errors import (
    EventNotFoundError,
    PermanentError,
    TransientError,
)
from integrations.common.models import EventData

EVENTS_URL = "https://graph.microsoft.com/v1.0/me/events"


class OutlookCalendarClient(ICalendarProvider):
    def create_event(self, access_token: str, event: EventData) -> str:
        body = self.build_body(event)
        response = self.send_request("POST", EVENTS_URL, access_token, body)
        return response.json()["id"]

    def update_event(
        self, access_token: str, external_event_id: str, event: EventData
    ) -> None:
        body = self.build_body(event)
        url = f"{EVENTS_URL}/{external_event_id}"
        self.send_request("PATCH", url, access_token, body)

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

        location = ""
        if event.location_name is not None:
            location = event.location_name

        return {
            "subject": event.title,
            "body": {"contentType": "text", "content": description},
            "location": {"displayName": location},
            "start": {
                "dateTime": to_utc_text(event.start_timestamp),
                "timeZone": "UTC",
            },
            "end": {
                "dateTime": to_utc_text(event.end_timestamp),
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
            raise TransientError(f"Outlook connection error: {error}")

        if response.is_success:
            return response

        if response.status_code == 404:
            raise EventNotFoundError(f"Outlook event not found: {url}")

        if response.status_code == 429 or response.status_code >= 500:
            raise TransientError(
                f"Outlook temporary error: HTTP {response.status_code}"
            )

        raise PermanentError(
            f"Outlook error: HTTP {response.status_code} {response.text}"
        )


def to_utc_text(value: datetime) -> str:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value.isoformat()
