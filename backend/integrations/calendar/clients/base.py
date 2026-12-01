from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarProvider(ABC):
    @abstractmethod
    def createEvent(self, accessToken: str, event: EventData) -> str:
        pass

    @abstractmethod
    def updateEvent(
        self, accessToken: str, externalEventId: str, event: EventData
    ) -> None:
        pass

    @abstractmethod
    def deleteEvent(self, accessToken: str, externalEventId: str) -> None:
        pass
