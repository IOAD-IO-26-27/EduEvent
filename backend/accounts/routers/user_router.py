from fastapi import APIRouter, Depends, HTTPException

from accounts.db import getSession
from accounts.schemas import CurrentUser, PublicProfile, UserProfile, UserUpdate
from accounts.services.account_service import AccountService, UserNotFoundError
from accounts.services.permission_service import permissionService

# komunikat 401 z openapi.yml dla GET i PATCH /user
requireLogin = permissionService.requirePermission(
    message="User must be logged in to see their profile."
)

router = APIRouter(tags=["user"])


@router.get("/user", response_model=UserProfile, response_model_exclude_none=True)
def getMe(
    currentUser: CurrentUser = Depends(requireLogin), session=Depends(getSession)
):
    return AccountService(session).getProfile(currentUser.id)


@router.patch("/user")
def updateMe(
    body: UserUpdate,
    currentUser: CurrentUser = Depends(requireLogin),
    session=Depends(getSession),
):
    AccountService(session).updateProfile(currentUser.id, body)


@router.get(
    "/user/{id:int}", response_model=PublicProfile, response_model_exclude_none=True
)
def getPublicProfile(id: int, session=Depends(getSession)):
    try:
        return AccountService(session).getPublicProfile(id)
    except UserNotFoundError:
        raise HTTPException(404, "User doesn't exist.")
