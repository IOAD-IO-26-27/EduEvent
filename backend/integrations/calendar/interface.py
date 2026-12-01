from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarSync(ABC):
    @abstractmethod
    def syncEvent(self, userId: int, event: EventData) -> None:
        pass

    @abstractmethod
    def removeEvent(self, userId: int, eventId: int) -> None:
        pass
