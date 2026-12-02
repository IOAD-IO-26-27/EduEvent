from sqlalchemy import func, or_, select

from accounts.models import (
    GroupPermission,
    LoginHistoryEntry,
    Permission,
    RegisterMethod,
    User,
    UserPermission,
    userGroupAssignments,
)
from accounts.repositories.base import BaseRepository
from accounts.schemas import UserFilter, fromTimestamp


class UserRepository(BaseRepository):

    def findById(self, id: int) -> User | None:
        return self._session.get(User, id)

    def findByIds(self, ids: list[int]) -> list[User]:
        return list(self._session.scalars(select(User).where(User.id.in_(ids))))

    def findByEmail(self, email: str) -> User | None:
        return self._session.scalars(select(User).where(User.email == email)).first()

    def existsByEmailOrUsername(self, email: str, username: str) -> bool:
        query = select(User.id).where(
            or_(User.email == email, User.username == username)
        )
        return self._session.scalars(query).first() is not None

    def add(self, user: User) -> User:
        # zapisuje też powiązane passwords i user_register_methods
        method = self._session.scalars(
            select(RegisterMethod).where(RegisterMethod.name == "password")
        ).first()
        if method is not None:
            user.registerMethods.append(method)
        # TODO(architekci): db.sql nie wstawia żadnych wierszy do register_methods,
        #  więc bez wiersza 'password' konto zapisuje się bez metody rejestracji.
        #  Prosimy o dodanie w db.sql:
        #  INSERT INTO register_methods (name) VALUES ('password');
        self._session.add(user)
        self._session.flush()
        return user

    def search(self, filter: UserFilter) -> list[User]:
        query = select(User)

        # TODO(architekci): wymagania nie definiują "ostatniej aktywności".
        #  Przyjmujemy czas ostatniego udanego logowania (z login_history).
        lastActivity = (
            select(func.max(LoginHistoryEntry.timestamp))
            .where(
                LoginHistoryEntry.userId == User.id,
                LoginHistoryEntry.success.is_(True),
            )
            .scalar_subquery()
        )

        dateRanges = [
            (User.createTimestamp, filter.startCreateDate, filter.endCreateDate),
            (
                User.deactivateTimestamp,
                filter.startDeactivationDate,
                filter.endDeactivationDate,
            ),
            (lastActivity, filter.startLastActivityDate, filter.endLastActivityDate),
        ]
        for column, start, end in dateRanges:
            if start is not None:
                query = query.where(column >= fromTimestamp(start))
            if end is not None:
                query = query.where(column <= fromTimestamp(end))

        if filter.loginDisabled is not None:
            query = query.where(User.allowLogin.is_(not filter.loginDisabled))
        if filter.username:
            query = query.where(User.username.ilike(f"%{filter.username}%"))
        if filter.name:
            query = query.where(User.name.ilike(f"%{filter.name}%"))
        if filter.surname:
            query = query.where(User.surname.ilike(f"%{filter.surname}%"))

        # użytkownik musi mieć każde z podanych uprawnień -
        # indywidualnie albo z grupy
        for name in filter.permissions:
            individual = (
                select(UserPermission.userId)
                .join(Permission, Permission.id == UserPermission.permissionId)
                .where(
                    UserPermission.userId == User.id,
                    UserPermission.allow.is_(True),
                    Permission.name == name,
                )
            )
            fromGroup = (
                select(userGroupAssignments.c.user_id)
                .join(
                    GroupPermission,
                    GroupPermission.groupId == userGroupAssignments.c.group_id,
                )
                .join(Permission, Permission.id == GroupPermission.permissionId)
                .where(
                    userGroupAssignments.c.user_id == User.id,
                    GroupPermission.allow.is_(True),
                    Permission.name == name,
                )
            )
            query = query.where(or_(individual.exists(), fromGroup.exists()))

        # stronicowanie po stronie bazy
        query = (
            query.order_by(User.id)
            .offset((filter.page - 1) * filter.size)
            .limit(filter.size)
        )
        return list(self._session.scalars(query))
