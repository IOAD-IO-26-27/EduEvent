from sqlalchemy import delete, select, update
from accounts import config
from accounts.models import PasswordResetRequest
from accounts.repositories.base import BaseRepository


class PasswordResetRepository(BaseRepository):

    def add(self, request: PasswordResetRequest) -> PasswordResetRequest:
        self._session.add(request)
        # flush, żeby żądanie dostało id (requestId wysyłany w mailu)
        self._session.flush()

        # retencja: zostaje tylko kilka najnowszych żądań użytkownika
        newest = (
            select(PasswordResetRequest.id)
            .where(PasswordResetRequest.userId == request.userId)
            .order_by(PasswordResetRequest.id.desc())
            .limit(config.PASSWORD_RESET_HISTORY_LIMIT)
        )
        self._session.execute(
            delete(PasswordResetRequest)
            .where(
                PasswordResetRequest.userId == request.userId,
                PasswordResetRequest.id.not_in(newest),
            )
            .execution_options(synchronize_session=False)
        )
        return request

    def findActive(self, id: int) -> PasswordResetRequest | None:
        return self._session.scalars(
            select(PasswordResetRequest).where(
                PasswordResetRequest.id == id,
                PasswordResetRequest.active.is_(True),
            )
        ).first()

    def deactivateAllForUser(self, userId: int):
        self._session.execute(
            update(PasswordResetRequest)
            .where(
                PasswordResetRequest.userId == userId,
                PasswordResetRequest.active.is_(True),
            )
            .values(active=False)
            .execution_options(synchronize_session=False)
        )
