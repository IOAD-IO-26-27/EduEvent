from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Provider(str, Enum):
    google = "google"
    microsoft = "microsoft"


@dataclass
class EventData:
    event_id: int
    title: str
    description: str | None
    start_timestamp: datetime
    end_timestamp: datetime
    location_name: str | None
