# A/C/stub_permissions.py
from collections.abc import Callable
from dataclasses import dataclass
from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials


@dataclass
class CurrentUser:
    id: int
    permissions: set[str]


class IPermissions:
    def __init__(self) -> None:
        self._users_by_token: dict[str, CurrentUser] = {
            "token-admin": CurrentUser(id=1, permissions={"admin"}),
            "token-organizator": CurrentUser(id=1, permissions={"organizator"}),
            "token-user": CurrentUser(id=3, permissions={"user"}),
        }
        self._users_by_id: dict[int, CurrentUser] = {
            user.id: user for user in self._users_by_token.values()
        }

    def getCurrentUser(self, token: str) -> CurrentUser:
        user = self._users_by_token.get(token)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
        return user

    def hasPermission(self, userId: int, name: str) -> bool:
        user = self._users_by_id.get(userId)
        if user is None:
            return False
        return name in user.permissions

    # def requirePermission(self, name: str) -> Callable:
    #     def _dependency(credentials: HTTPAuthorizationCredentials | None = None) -> CurrentUser:
    #         if credentials is None or not credentials.credentials:
    #             raise HTTPException(
    #                 status_code=status.HTTP_401_UNAUTHORIZED,
    #                 detail="Missing token",
    #             )
    #         user = self.getCurrentUser(credentials.credentials)
    #         if not self.hasPermission(user.id, name):
    #             raise HTTPException(
    #                 status_code=status.HTTP_403_FORBIDDEN,
    #                 detail="Forbidden",
    #             )
    #         return user

    #     return _dependency
