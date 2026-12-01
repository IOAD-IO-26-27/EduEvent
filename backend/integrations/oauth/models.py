from datetime import datetime, timedelta

from sqlalchemy.orm import Mapped, mapped_column

from integrations.common.db import Base, utcNow


class OAuthToken(Base):
    __tablename__ = "oauth_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    provider: Mapped[str]
    access_token: Mapped[str]
    refresh_token: Mapped[str | None]
    expires_at: Mapped[datetime]
    create_timestamp: Mapped[datetime] = mapped_column(default=utcNow)
    last_update_timestamp: Mapped[datetime] = mapped_column(
        default=utcNow, onupdate=utcNow
    )

    def isExpired(self) -> bool:
        return utcNow() >= self.expires_at - timedelta(minutes=1)


class OAuthState(Base):
    __tablename__ = "oauth_states"

    state: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    provider: Mapped[str]
    expires_at: Mapped[datetime]
    create_timestamp: Mapped[datetime] = mapped_column(default=utcNow)

    def isExpired(self) -> bool:
        return utcNow() >= self.expires_at
