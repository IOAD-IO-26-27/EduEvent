from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarSync(ABC):
    @abstractmethod
    def syncEvent(self, user_id: int, event: EventData) -> None:
        pass

    @abstractmethod
    def removeEvent(self, user_id: int, event_id: int) -> None:
        pass
