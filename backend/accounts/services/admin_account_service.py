from sqlalchemy.exc import IntegrityError

from accounts.models import LoginHistoryEntry, User, utcnow
from accounts.repositories.login_history_repository import LoginHistoryRepository
from accounts.repositories.permission_repository import PermissionRepository
from accounts.repositories.user_repository import UserRepository
from accounts.schemas import (
    AdminUserDetails,
    AdminUserUpdate,
    UserFilter,
    UserSchema,
    toTimestamp,
)
from accounts.services.account_service import UserNotFoundError
from accounts.services.auth_service import UserAlreadyExistsError


class AdminAccountService:

    def __init__(self, session):
        self._users = UserRepository(session)
        self._permissions = PermissionRepository(session)
        self._history = LoginHistoryRepository(session)

    def listUsers(self, filter: UserFilter) -> list[User]:
        return self._users.search(filter)

    def getUserDetails(self, userId: int) -> AdminUserDetails:
        user = self._users.findById(userId)
        if user is None:
            raise UserNotFoundError()

        return AdminUserDetails(
            user=UserSchema(
                id=user.id,
                email=user.email,
                username=user.username,
                name=user.name,
                surname=user.surname,
                profileUrl=user.profileUrl,
                description=user.description,
                createTimestamp=toTimestamp(user.createTimestamp),
                lastUpdateTimestamp=toTimestamp(user.lastUpdateTimestamp),
            ),
            allowLogin=user.allowLogin,
            # uprawnienia nadane indywidualnie (te, które zmienia PATCH),
            # uprawnienia z grup wynikają z listy groups
            permissions=[p.permission.name for p in user.permissions if p.allow],
            groups=self._permissions.getGroups(user.id),
        )

    def updateUser(self, userId: int, data: AdminUserUpdate):
        user = self._users.findById(userId)
        if user is None:
            raise UserNotFoundError()
        changes = data.model_dump(exclude_none=True)

        if "allowLogin" in changes:
            if changes.pop("allowLogin"):
                self.unlockUser(userId)
            else:
                user.lock()

        if "permissions" in changes:
            newPermissions = set(changes.pop("permissions"))
            oldPermissions = {p.permission.name for p in user.permissions if p.allow}
            for name in newPermissions:
                self.setUserPermission(userId, name, True)
            # uprawnienia usunięte z listy zostają odebrane (allow = False)
            for name in oldPermissions - newPermissions:
                self.setUserPermission(userId, name, False)

        # pozostałe pola: email, username, name, surname
        for field, value in changes.items():
            setattr(user, field, value)
        user.touch()

        try:
            self._users.commit()
        except IntegrityError:
            # e-mail albo username zajęty przez inne konto (UNIQUE w db.sql)
            self._users.rollback()
            raise UserAlreadyExistsError()

    def unlockUser(self, userId: int):
        self._users.findById(userId).unlock()

    def setUserPermission(self, userId: int, name: str, allow: bool):
        self._permissions.setUserPermission(userId, name, allow)

    def deactivateUsers(self, userIds: list[int]) -> list[int]:
        now = utcnow()
        deactivated = []
        # nieistniejące id nie wracają z findByIds, już dezaktywowane pomijamy
        for user in self._users.findByIds(userIds):
            if user.isActive():
                user.deactivate(now)
                deactivated.append(user.id)

        # wszystko w jednej transakcji - przy błędzie bazy żadne konto
        # się nie zmienia
        try:
            self._users.commit()
        except Exception:
            self._users.rollback()
            raise
        return deactivated

    def getLoginHistory(self, userId: int) -> list[LoginHistoryEntry]:
        return self._history.listForUser(userId)
