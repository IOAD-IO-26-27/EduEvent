from fastapi import APIRouter, Depends, HTTPException, Request
from accounts.db import getSession
from accounts.schemas import (
    CurrentUser,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetConfirm,
    ResetRequest,
    TokenPair,
)
from accounts.services.auth_service import (
    AuthService,
    InvalidCredentialsError,
    InvalidResetRequestError,
    UserAlreadyExistsError,
)
from accounts.services.permission_service import permissionService

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=TokenPair)
def login(body: LoginRequest, request: Request, session=Depends(getSession)):
    ip = request.client.host if request.client else None
    try:
        return AuthService(session).authenticate(body.email, body.password, ip)
    except InvalidCredentialsError:
        raise HTTPException(401, "Email and/or password is incorrect.")


@router.post("/auth/register", response_model=TokenPair, status_code=201)
def register(body: RegisterRequest, session=Depends(getSession)):
    try:
        return AuthService(session).register(body)
    except UserAlreadyExistsError:
        raise HTTPException(401, "Email and/or username already in use.")


@router.post("/auth/refresh", response_model=TokenPair)
def refresh(body: RefreshRequest, session=Depends(getSession)):
    try:
        return AuthService(session).refresh(body.refreshToken)
    except InvalidCredentialsError:
        raise HTTPException(401, "Refresh token is invalid or expired.")


@router.post("/auth/logout")
def logout(
    currentUser: CurrentUser = Depends(
        permissionService.requirePermission(message="User is not authenticated.")
    ),
    session=Depends(getSession),
):
    AuthService(session).logout(currentUser.id)


@router.post("/auth/password-reset/request")
def requestPasswordReset(body: ResetRequest, session=Depends(getSession)):
    # zawsze 200, nawet jak konta nie ma (openapi.yml)
    AuthService(session).requestPasswordReset(body.email)


@router.post("/auth/password-reset/confirm")
def confirmPasswordReset(body: ResetConfirm, session=Depends(getSession)):
    try:
        AuthService(session).confirmPasswordReset(body.requestId, body.newPassword)
    except InvalidResetRequestError:
        raise HTTPException(
            400, "Reset request is invalid or expired (older than 15 minutes)."
        )
