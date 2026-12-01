from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarProvider(ABC):
    @abstractmethod
    def create_event(self, access_token: str, event: EventData) -> str:
        pass

    @abstractmethod
    def update_event(
        self, access_token: str, external_event_id: str, event: EventData
    ) -> None:
        pass

    @abstractmethod
    def delete_event(self, access_token: str, external_event_id: str) -> None:
        pass
