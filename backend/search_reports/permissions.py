from typing import Protocol

from pydantic import BaseModel


# TODO(architekci): po scaleniu z p6-accounts zamienic na
# accounts.schemas.CurrentUser i podpiac permissionService z accounts
class CurrentUser(BaseModel):
    id: int
    permissions: set[str] = set()


# Interfejs IPermissions z modulu 3, te same sygnatury co PermissionService.
# Protocol, bo klasa M3 nie dziedziczy po naszym interfejsie, wystarczy ze ma te metody
class IPermissions(Protocol):
    def getCurrentUser(self, token: str) -> CurrentUser: ...

    def hasPermission(self, user: CurrentUser, permission: str) -> bool: ...
