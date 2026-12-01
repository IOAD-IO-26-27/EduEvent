from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarProvider(ABC):
    @abstractmethod
    def createEvent(self, access_token: str, event: EventData) -> str:
        pass

    @abstractmethod
    def updateEvent(
        self, access_token: str, external_event_id: str, event: EventData
    ) -> None:
        pass

    @abstractmethod
    def deleteEvent(self, access_token: str, external_event_id: str) -> None:
        pass
