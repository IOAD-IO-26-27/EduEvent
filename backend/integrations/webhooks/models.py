from datetime import datetime

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from integrations.common.db import Base, utc_now


class WebhookNotification(Base):
    __tablename__ = "webhook_notifications"

    webhook_id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str]
    payload_json: Mapped[dict] = mapped_column(JSONB)
    target_url: Mapped[str]
    status: Mapped[str] = mapped_column(default="PENDING")
    retry_count: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None]
    create_timestamp: Mapped[datetime] = mapped_column(default=utc_now)
    last_update_timestamp: Mapped[datetime] = mapped_column(
        default=utc_now, onupdate=utc_now
    )

    def increment_retry(self) -> None:
        self.retry_count = self.retry_count + 1
