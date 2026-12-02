from abc import ABC, abstractmethod

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from accounts.db import SessionLocal
from accounts.repositories.permission_repository import PermissionRepository
from accounts.schemas import CurrentUser
from accounts.security import InvalidTokenError, tokenService

# odczytuje nagłówek "Authorization: Bearer <token>"
bearer = HTTPBearer(auto_error=False)


class UnauthorizedError(Exception):
    pass


class IPermissions(ABC):

    @abstractmethod
    def getCurrentUser(self, token: str) -> CurrentUser:
        pass

    # TODO(architekci): w issue jest hasPermission(user, permission) i tak to
    #  zrobiliśmy (user = CurrentUser z getCurrentUser). Na naszym diagramie klas
    #  jest hasPermission(userId, name) i tak woła to Moduł 4, a Moduł 6 woła
    #  wersję z issue. Prosimy o ustalenie jednej wersji.
    @abstractmethod
    def hasPermission(self, user: CurrentUser, permission: str) -> bool:
        pass

    @abstractmethod
    def requirePermission(self, permission: str):
        pass


class PermissionService(IPermissions):

    def getCurrentUser(self, token: str) -> CurrentUser:
        try:
            claims = tokenService.decodeAccess(token)
        except InvalidTokenError:
            raise UnauthorizedError()

        return CurrentUser(
            id=claims.sub, permissions=self.getEffectivePermissions(claims.sub)
        )

    def getEffectivePermissions(self, userId: int) -> set[str]:
        # uprawnienia z user_permissions oraz group_permissions (allow)
        with SessionLocal() as session:
            return PermissionRepository(session).getEffectivePermissions(userId)

    def hasPermission(self, user: CurrentUser, permission: str) -> bool:
        # administrator ma wszystkie uprawnienia
        return permission in user.permissions or "admin" in user.permissions

    def requirePermission(self, permission: str | None = None, message: str = None):
        # Zwraca zależność FastAPI.
        # Bez argumentu sprawdza tylko, czy użytkownik jest zalogowany.
        # message - parametr do komunikatów, który każdy moduł może dostosować
        def dependency(
            credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
        ) -> CurrentUser:
            if credentials is None:
                raise HTTPException(
                    401, message or "Access token is missing or invalid"
                )
            try:
                user = self.getCurrentUser(credentials.credentials)
            except UnauthorizedError:
                raise HTTPException(
                    401, message or "Access token is missing or invalid"
                )
            if permission is not None and not self.hasPermission(user, permission):
                raise HTTPException(401, message or "User doesn't have permission")
            return user

        return dependency


permissionService = PermissionService()
