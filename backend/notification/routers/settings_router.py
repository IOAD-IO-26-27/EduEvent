from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Response, status

from notification.dependencies import get_current_user, get_settings_service
from notification.interfaces import CurrentUser
from notification.services.settings_service import SettingsService

router = APIRouter(prefix="/user/settings", tags=["user"])
SettingsRouter = router


@router.get("", status_code=status.HTTP_200_OK)
def get_user_settings(
    current_user: CurrentUser = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
) -> dict[str, bool]:
    return service.get_user_settings(user_id=current_user.id)


@router.patch("", status_code=status.HTTP_200_OK)
def update_user_settings(
    body: dict[str, Any] = Body(...),
    current_user: CurrentUser = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
) -> Response:
    try:
        if "emailNotifications" in body:
            service.update_email_preference(
                user_id=current_user.id,
                enabled=bool(body["emailNotifications"]),
            )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user settings",
        ) from exc
    return Response(status_code=status.HTTP_200_OK)
