from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class EventData:
    eventId: int
    title: str
    description: str | None
    startTimestamp: datetime
    endTimestamp: datetime
    locationName: str | None


class ICalendarSync(ABC):
    @abstractmethod
    def syncEvent(self, userId: int, event: EventData) -> None:
        pass

    @abstractmethod
    def removeEvent(self, userId: int, eventId: int) -> None:
        pass


class CalendarIntegrationService(ICalendarSync):

    def syncEvent(self, userId: int, event: EventData) -> None:
        print("syncEvent")

    def removeEvent(self, userId: int, eventId: int) -> None:
        print("removeEvent")
