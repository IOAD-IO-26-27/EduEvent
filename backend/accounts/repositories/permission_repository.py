from sqlalchemy import select

from accounts.models import (
    GroupPermission,
    Permission,
    UserPermission,
    userGroupAssignments,
)
from accounts.repositories.base import BaseRepository


class PermissionRepository(BaseRepository):

    def getEffectivePermissions(self, userId: int) -> set[str]:
        # uprawnienia z grup, do których należy użytkownik
        groupRows = self._session.execute(
            select(Permission.name, GroupPermission.allow)
            .join(GroupPermission, GroupPermission.permissionId == Permission.id)
            .join(
                userGroupAssignments,
                userGroupAssignments.c.group_id == GroupPermission.groupId,
            )
            .where(userGroupAssignments.c.user_id == userId)
        )
        permissions = {name for name, allow in groupRows if allow}

        # TODO(architekci): wymagania nie mówią, co ma pierwszeństwo, gdy uprawnienie
        #  indywidualne i grupowe się różnią. Przyjmujemy, że indywidualne wygrywa:
        #  allow=True dodaje uprawnienie, allow=False je odbiera.
        userRows = self._session.execute(
            select(Permission.name, UserPermission.allow)
            .join(UserPermission, UserPermission.permissionId == Permission.id)
            .where(UserPermission.userId == userId)
        )
        for name, allow in userRows:
            if allow:
                permissions.add(name)
            else:
                permissions.discard(name)

        return permissions

    def setUserPermission(self, userId: int, name: str, allow: bool):
        permission = self._session.scalars(
            select(Permission).where(Permission.name == name)
        ).first()
        if permission is None:
            # TODO(architekci): db.sql nie wstawia żadnych uprawnień do tabeli
            #  permissions (nawet "admin"), więc nie ma czego przypisać. Prosimy
            #  o dodanie listy uprawnień w db.sql
            #  Do tego czasu nieznane nazwy uprawnień są pomijane.
            return

        assignment = self._session.get(UserPermission, (userId, permission.id))
        if assignment is None:
            self._session.add(
                UserPermission(userId=userId, permissionId=permission.id, allow=allow)
            )
        else:
            assignment.allow = allow

    def getGroups(self, userId: int) -> list[int]:
        return list(
            self._session.scalars(
                select(userGroupAssignments.c.group_id).where(
                    userGroupAssignments.c.user_id == userId
                )
            )
        )
