from typing import Protocol

from pydantic import BaseModel


# TODO(architekci): po scaleniu z p6-accounts zamienic na
# accounts.schemas.CurrentUser i podpiac permissionService z accounts
class CurrentUser(BaseModel):
    id: int
    permissions: set[str] = set()


# TODO(architekci): po scaleniu zamienic na
#  from accounts.services.permission_service import UnauthorizedError
#  (ten wyjatek zglasza getCurrentUser przy zlym lub wygaslym tokenie)
class UnauthorizedError(Exception):
    pass


# Interfejs IPermissions z modulu 3, te same sygnatury co PermissionService.
# Protocol, bo klasa M3 nie dziedziczy po naszym interfejsie, wystarczy ze ma te metody
class IPermissions(Protocol):
    def getCurrentUser(self, token: str) -> CurrentUser: ...

    def hasPermission(self, user: CurrentUser, permission: str) -> bool: ...


def getPermissions() -> IPermissions:
    # TODO(architekci): podpiac modul 3:
    #      from accounts.services.permission_service import permissionService
    #      return permissionService
    #  W testach podmieniamy przez app.dependency_overrides
    raise NotImplementedError("Modul 3 (IPermissions) nie jest jeszcze podpiety")
