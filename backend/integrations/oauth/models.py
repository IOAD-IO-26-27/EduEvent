from datetime import datetime, timedelta

from sqlalchemy.orm import Mapped, mapped_column

from integrations.common.db import Base, utcNow


class OAuthToken(Base):
    __tablename__ = "oauth_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    userId: Mapped[int] = mapped_column("user_id")
    provider: Mapped[str]
    accessToken: Mapped[str] = mapped_column("access_token")
    refreshToken: Mapped[str | None] = mapped_column("refresh_token")
    expiresAt: Mapped[datetime] = mapped_column("expires_at")
    createTimestamp: Mapped[datetime] = mapped_column(
        "create_timestamp", default=utcNow
    )
    lastUpdateTimestamp: Mapped[datetime] = mapped_column(
        "last_update_timestamp", default=utcNow, onupdate=utcNow
    )

    def isExpired(self) -> bool:
        return utcNow() >= self.expiresAt - timedelta(minutes=1)


class OAuthState(Base):
    __tablename__ = "oauth_states"

    state: Mapped[str] = mapped_column(primary_key=True)
    userId: Mapped[int] = mapped_column("user_id")
    provider: Mapped[str]
    expiresAt: Mapped[datetime] = mapped_column("expires_at")
    createTimestamp: Mapped[datetime] = mapped_column(
        "create_timestamp", default=utcNow
    )

    def isExpired(self) -> bool:
        return utcNow() >= self.expiresAt
