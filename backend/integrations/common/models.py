from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Provider(str, Enum):
    google = "google"
    microsoft = "microsoft"


@dataclass
class EventData:
    eventId: int
    title: str
    description: str | None
    startTimestamp: datetime
    endTimestamp: datetime
    locationName: str | None
