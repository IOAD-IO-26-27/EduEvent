from abc import ABC, abstractmethod

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from accounts.db import SessionLocal
from accounts.repositories.permission_repository import PermissionRepository
from accounts.repositories.user_repository import UserRepository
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

        # własna sesja, żeby inne moduły mogły wołać tę metodę
        # bez sesji z FastAPI
        with SessionLocal() as session:
            user = UserRepository(session).findById(claims.sub)
            # zablokowane i dezaktywowane konto traci dostęp także z ważnym tokenem
            if user is None or not user.canLogin():
                raise UnauthorizedError()

        return CurrentUser(
            id=user.id, permissions=self.getEffectivePermissions(user.id)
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

# zależność dla endpointów, które wymagają tylko zalogowania
requireLogin = permissionService.requirePermission()
