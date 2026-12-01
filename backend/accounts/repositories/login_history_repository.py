from datetime import datetime

from sqlalchemy import delete, func, select

from accounts.models import LoginHistoryEntry
from accounts.repositories.base import BaseRepository


class LoginHistoryRepository(BaseRepository):

    def add(self, entry: LoginHistoryEntry):
        self._session.add(entry)

    def countFailedSince(self, userId: int, since: datetime) -> int:
        return self._session.scalar(
            select(func.count())
            .select_from(LoginHistoryEntry)
            .where(
                LoginHistoryEntry.userId == userId,
                LoginHistoryEntry.success.is_(False),
                LoginHistoryEntry.timestamp >= since,
            )
        )

    def listForUser(self, userId: int) -> list[LoginHistoryEntry]:
        query = (
            select(LoginHistoryEntry)
            .where(LoginHistoryEntry.userId == userId)
            .order_by(LoginHistoryEntry.timestamp.desc())
        )
        return list(self._session.scalars(query))

    def trimToLimit(self, userId: int, limit: int = 50):
        newest = (
            select(LoginHistoryEntry.id)
            .where(LoginHistoryEntry.userId == userId)
            .order_by(LoginHistoryEntry.timestamp.desc(), LoginHistoryEntry.id.desc())
            .limit(limit)
        )
        self._session.execute(
            delete(LoginHistoryEntry)
            .where(
                LoginHistoryEntry.userId == userId,
                LoginHistoryEntry.id.not_in(newest),
            )
            .execution_options(synchronize_session=False)
        )
