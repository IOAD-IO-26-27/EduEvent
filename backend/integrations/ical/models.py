from dataclasses import dataclass
from datetime import datetime


@dataclass
class EventData:
    event_id: int
    title: str
    description: str | None
    start_timestamp: datetime
    end_timestamp: datetime
    location_name: str | None
