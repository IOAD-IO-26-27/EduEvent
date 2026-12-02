from datetime import datetime

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Identity,
    Integer,
    Text,
    false,
    func,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class Notification(Base):
    """Treść powiadomienia systemowego (tabela `notifications`)."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(
        Integer, Identity(always=False), primary_key=True
    )
    timestamp: Mapped[datetime] = mapped_column(
        TIMESTAMP, nullable=False, server_default=func.current_timestamp()
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)

    user_notifications: Mapped[list["UserNotification"]] = relationship(
        back_populates="notification",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class UserNotification(Base):
    """Przypisanie powiadomienia do użytkownika z flagą `read`."""

    __tablename__ = "user_notifications"

    notification_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("notifications.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false()
    )

    notification: Mapped[Notification] = relationship(
        back_populates="user_notifications"
    )


class UserSettings(Base):
    """Preferencje powiadomień użytkownika (tabela `user_settings`)."""

    __tablename__ = "user_settings"

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    email_notifications: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )


class PushSubscription(Base):
    """Subskrypcja Web Push jednego urządzenia (tabela `user_push_subscriptions`).

    Kluczem głównym jest `endpoint`, więc jeden użytkownik może mieć wiele
    urządzeń. Pola `auth` i `p256dh` to klucze szyfrowania ładunku (VAPID).
    """

    __tablename__ = "user_push_subscriptions"

    endpoint: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    auth: Mapped[str] = mapped_column(Text, nullable=False)
    p256dh: Mapped[str] = mapped_column(Text, nullable=False)
