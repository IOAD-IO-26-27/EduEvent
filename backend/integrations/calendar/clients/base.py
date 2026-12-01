from abc import ABC, abstractmethod

from integrations.common.models import EventData


class ICalendarProvider(ABC):
    @abstractmethod
    async def create_event(self, access_token: str, event: EventData) -> str: ...

    @abstractmethod
    async def update_event(
        self, access_token: str, external_event_id: str, event: EventData
    ) -> None: ...

    @abstractmethod
    async def delete_event(self, access_token: str, external_event_id: str) -> None: ...
