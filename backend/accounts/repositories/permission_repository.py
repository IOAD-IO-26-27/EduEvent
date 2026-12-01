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
