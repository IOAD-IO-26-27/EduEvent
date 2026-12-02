from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class EventData:
    event_id: int
    title: str
    description: str | None = None
    start_timestamp: datetime | int | None = None
    end_timestamp: datetime | int | None = None
    location_name: str | None = None


class INotifTrigger:
    def handle_event_trigger(
        self,
        event_id: int,
        trigger_type: str,
        recipient_user_ids: list[int] | None = None,
        event_data: EventData | None = None,
    ) -> None:
        print("handle_event_trigger")
