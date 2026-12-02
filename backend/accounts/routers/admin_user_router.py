from fastapi import APIRouter, Body, Depends, HTTPException, Query

from accounts.db import getSession
from accounts.schemas import (
    AdminUserDetails,
    AdminUserUpdate,
    LoginEntry,
    UserAdminView,
    UserFilter,
    toTimestamp,
)
from accounts.services.account_service import UserNotFoundError
from accounts.services.admin_account_service import AdminAccountService
from accounts.services.auth_service import UserAlreadyExistsError
from accounts.services.permission_service import permissionService

router = APIRouter(tags=["admin"])


@router.get(
    "/admin/user",
    response_model=list[UserAdminView],
    response_model_exclude_none=True,
    dependencies=[
        Depends(
            permissionService.requirePermission(
                "admin", "User doesn't have permission to list all users."
            )
        )
    ],
)
def listUsers(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    startCreateDate: float | None = None,
    endCreateDate: float | None = None,
    startDeactivationDate: float | None = None,
    endDeactivationDate: float | None = None,
    startLastActivityDate: float | None = None,
    endLastActivityDate: float | None = None,
    loginDisabled: bool | None = None,
    username: str | None = None,
    name: str | None = None,
    surname: str | None = None,
    permissions: list[str] = Query([]),
    session=Depends(getSession),
):
    filter = UserFilter(
        page=page,
        size=size,
        startCreateDate=startCreateDate,
        endCreateDate=endCreateDate,
        startDeactivationDate=startDeactivationDate,
        endDeactivationDate=endDeactivationDate,
        startLastActivityDate=startLastActivityDate,
        endLastActivityDate=endLastActivityDate,
        loginDisabled=loginDisabled,
        username=username,
        name=name,
        surname=surname,
        permissions=permissions,
    )
    users = AdminAccountService(session).listUsers(filter)
    return [
        UserAdminView(
            userId=user.id,
            email=user.email,
            allowLogin=user.allowLogin,
            username=user.username,
            name=user.name,
            surname=user.surname,
            profileUrl=user.profileUrl,
            description=user.description,
            createTimestamp=toTimestamp(user.createTimestamp),
            deactivateTimestamp=toTimestamp(user.deactivateTimestamp),
            lastUpdateTimestamp=toTimestamp(user.lastUpdateTimestamp),
        )
        for user in users
    ]


@router.delete(
    "/admin/user",
    response_model=list[str],
    dependencies=[
        Depends(
            permissionService.requirePermission(
                "admin", "User doesn't have permission to delete users"
            )
        )
    ],
)
def deactivateUsers(userIds: list[str] = Body(...), session=Depends(getSession)):
    # w openapi.yml id są tekstem, w bazie liczbami - pomijamy wartości, które
    # nie są liczbą (takie konto i tak nie istnieje)
    ids = [int(userId) for userId in userIds if userId.isdigit()]
    deactivated = AdminAccountService(session).deactivateUsers(ids)
    return [str(userId) for userId in deactivated]


@router.get(
    "/admin/user/{id:int}",
    response_model=AdminUserDetails,
    response_model_exclude_none=True,
    dependencies=[
        Depends(
            permissionService.requirePermission(
                "admin", "User doesn't have permission to view user details."
            )
        )
    ],
)
def getUser(id: int, session=Depends(getSession)):
    try:
        return AdminAccountService(session).getUserDetails(id)
    except UserNotFoundError:
        raise HTTPException(404, "User doesn't exist.")


@router.patch(
    "/admin/user/{id:int}",
    dependencies=[
        Depends(
            permissionService.requirePermission(
                "admin", "User doesn't have permission to update users."
            )
        )
    ],
)
def updateUser(id: int, body: AdminUserUpdate, session=Depends(getSession)):
    try:
        AdminAccountService(session).updateUser(id, body)
    except UserNotFoundError:
        raise HTTPException(404, "User doesn't exist.")
    except UserAlreadyExistsError:
        # TODO(architekci): openapi.yml nie przewiduje odpowiedzi dla zajętego
        #  e-maila/username przy edycji przez administratora - zwracamy 400
        raise HTTPException(400, "Email and/or username already in use.")


@router.get(
    "/admin/user/{id:int}/logins",
    response_model=list[LoginEntry],
    dependencies=[
        Depends(
            permissionService.requirePermission(
                "admin", "User doesn't have permission to view user login history."
            )
        )
    ],
)
def getLoginHistory(id: int, session=Depends(getSession)):
    entries = AdminAccountService(session).getLoginHistory(id)
    return [
        LoginEntry(
            method=entry.method,
            timestamp=toTimestamp(entry.timestamp),
            success=entry.success,
        )
        for entry in entries
    ]
