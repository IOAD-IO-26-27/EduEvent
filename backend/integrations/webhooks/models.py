from datetime import datetime

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from integrations.common.db import Base, utcNow


class WebhookNotification(Base):
    __tablename__ = "webhook_notifications"

    webhookId: Mapped[int] = mapped_column("webhook_id", primary_key=True)
    eventType: Mapped[str] = mapped_column("event_type")
    payloadJson: Mapped[dict] = mapped_column("payload_json", JSONB)
    targetUrl: Mapped[str] = mapped_column("target_url")
    status: Mapped[str] = mapped_column(default="PENDING")
    retryCount: Mapped[int] = mapped_column("retry_count", default=0)
    lastError: Mapped[str | None] = mapped_column("last_error")
    createTimestamp: Mapped[datetime] = mapped_column(
        "create_timestamp", default=utcNow
    )
    lastUpdateTimestamp: Mapped[datetime] = mapped_column(
        "last_update_timestamp", default=utcNow, onupdate=utcNow
    )
