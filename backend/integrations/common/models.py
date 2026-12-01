from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class Provider(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"


class EventData(BaseModel):
    event_id: int
    title: str
    description: str | None = None
    start_timestamp: datetime
    end_timestamp: datetime
    location_name: str | None = None
