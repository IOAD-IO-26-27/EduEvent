from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from integrations.common.db import Base, utcNow


class CalendarSyncTask(Base):
    __tablename__ = "calendar_sync_tasks"

    taskId: Mapped[int] = mapped_column("task_id", primary_key=True)
    userId: Mapped[int] = mapped_column("user_id")
    eventId: Mapped[int] = mapped_column("event_id")
    provider: Mapped[str]
    externalEventId: Mapped[str | None] = mapped_column("external_event_id")
    syncStatus: Mapped[str] = mapped_column("sync_status", default="PENDING")
    lastSyncedAt: Mapped[datetime | None] = mapped_column("last_synced_at")
    attempts: Mapped[int] = mapped_column(default=0)
    lastError: Mapped[str | None] = mapped_column("last_error")
    createTimestamp: Mapped[datetime] = mapped_column(
        "create_timestamp", default=utcNow
    )
    lastUpdateTimestamp: Mapped[datetime] = mapped_column(
        "last_update_timestamp", default=utcNow, onupdate=utcNow
    )

    def markAsSynced(self, externalEventId: str) -> None:
        self.externalEventId = externalEventId
        self.syncStatus = "SYNCED"
        self.lastSyncedAt = utcNow()
        self.lastError = None

    def markAsFailed(self, error: str = None) -> None:
        self.syncStatus = "FAILED"
        self.lastError = error
