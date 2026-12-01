from datetime import datetime
from enum import StrEnum

from sqlalchemy.orm import Mapped, mapped_column

from integrations.common.db import Base, utc_now


class SyncStatus(StrEnum):
    PENDING = "PENDING"
    SYNCED = "SYNCED"
    FAILED = "FAILED"


class CalendarSyncTask(Base):
    __tablename__ = "calendar_sync_tasks"

    task_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    event_id: Mapped[int]
    provider: Mapped[str]
    external_event_id: Mapped[str | None]
    sync_status: Mapped[str] = mapped_column(default=SyncStatus.PENDING)
    last_synced_at: Mapped[datetime | None]
    attempts: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None]
    create_timestamp: Mapped[datetime] = mapped_column(default=utc_now)
    last_update_timestamp: Mapped[datetime] = mapped_column(
        default=utc_now, onupdate=utc_now
    )

    def mark_as_synced(self, external_event_id: str) -> None:
        self.external_event_id = external_event_id
        self.sync_status = SyncStatus.SYNCED
        self.last_synced_at = utc_now()
        self.last_error = None

    def mark_as_failed(self, error: str | None = None) -> None:
        self.sync_status = SyncStatus.FAILED
        self.last_error = error
