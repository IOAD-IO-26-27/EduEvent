from fastapi import APIRouter, Depends, HTTPException

from accounts.db import getSession
from accounts.schemas import CurrentUser, PublicProfile, UserProfile, UserUpdate
from accounts.services.account_service import AccountService, UserNotFoundError
from accounts.services.permission_service import requireLogin

router = APIRouter(tags=["user"])


@router.get("/user", response_model=UserProfile, response_model_exclude_none=True)
def getMe(
    currentUser: CurrentUser = Depends(requireLogin), session=Depends(getSession)
):
    user = AccountService(session).getProfile(currentUser.id)
    return UserProfile.model_validate(user, from_attributes=True)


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
        user = AccountService(session).getPublicProfile(id)
    except UserNotFoundError:
        raise HTTPException(404, "User doesn't exist.")
    return PublicProfile.model_validate(user, from_attributes=True)
