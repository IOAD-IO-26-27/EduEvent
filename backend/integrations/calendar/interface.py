from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarSync(ABC):
    @abstractmethod
    def sync_event(self, user_id: int, event: EventData) -> None:
        pass

    @abstractmethod
    def remove_event(self, user_id: int, event_id: int) -> None:
        pass
