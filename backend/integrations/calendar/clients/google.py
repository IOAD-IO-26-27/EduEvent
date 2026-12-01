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
    def createEvent(self, accessToken: str, event: EventData) -> str:
        body = self.buildBody(event)
        response = self.sendRequest("POST", EVENTS_URL, accessToken, body)
        return response.json()["id"]

    def updateEvent(
        self, accessToken: str, externalEventId: str, event: EventData
    ) -> None:
        body = self.buildBody(event)
        url = f"{EVENTS_URL}/{externalEventId}"
        response = self.sendRequest("PATCH", url, accessToken, body)
        if response.json()["status"] == "cancelled":
            raise EventNotFoundError(f"Google Calendar event was deleted: {url}")

    def deleteEvent(self, accessToken: str, externalEventId: str) -> None:
        url = f"{EVENTS_URL}/{externalEventId}"
        try:
            self.sendRequest("DELETE", url, accessToken, None)
        except EventNotFoundError:
            pass

    def buildBody(self, event: EventData) -> dict:
        eventLink = f"{config.FRONTEND_BASE_URL}/event/{event.eventId}"
        description = eventLink
        if event.description is not None:
            description = event.description + "\n\n" + eventLink

        return {
            "summary": event.title,
            "description": description,
            "location": event.locationName,
            "start": {
                "dateTime": event.startTimestamp.isoformat(),
                "timeZone": "UTC",
            },
            "end": {
                "dateTime": event.endTimestamp.isoformat(),
                "timeZone": "UTC",
            },
        }

    def sendRequest(
        self, method: str, url: str, accessToken: str, body: dict | None
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {accessToken}"}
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
