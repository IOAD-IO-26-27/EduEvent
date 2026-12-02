from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status

from notification.dependencies import get_current_user, get_notification_service
from notification.interfaces import CurrentUser
from notification.schemas import NotificationPage, NotificationReadUpdate
from notification.services.notification_service import NotificationService

router = APIRouter(prefix="/user/notifications", tags=["user"])
NotificationRouter = router


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=NotificationPage,
    response_model_exclude_none=True,
)
def get_notifications(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    current_user: CurrentUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    return service.get_user_notifications(
        user_id=current_user.id, page=page, size=size
    )


@router.patch("", status_code=status.HTTP_200_OK)
def mark_notifications_read(
    updates: list[NotificationReadUpdate] = Body(...),
    current_user: CurrentUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
) -> Response:
    try:
        service.update_read_statuses(
            user_id=current_user.id,
            updates=[u.model_dump() for u in updates],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update notification statuses",
        ) from exc
    return Response(status_code=status.HTTP_200_OK)
