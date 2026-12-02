from fastapi import APIRouter, Body, Depends, HTTPException, Response, status

from notification.dependencies import get_current_user, get_push_service
from notification.interfaces import CurrentUser
from notification.schemas import PushSubCreate, PushSubUpdate
from notification.services.push_service import PushService

router = APIRouter(prefix="/user/notifications/push", tags=["user"])
PushRouter = router


@router.post("", status_code=status.HTTP_201_CREATED)
def register_push_subscription(
    body: PushSubCreate,
    current_user: CurrentUser = Depends(get_current_user),
    service: PushService = Depends(get_push_service),
) -> Response:
    try:
        service.register_subscription(
            user_id=current_user.id, sub=body.model_dump()
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register push notification subscription",
        ) from exc
    return Response(status_code=status.HTTP_201_CREATED)


@router.patch("", status_code=status.HTTP_200_OK)
def update_push_subscription(
    body: PushSubUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    service: PushService = Depends(get_push_service),
) -> Response:
    try:
        service.update_subscription(
            user_id=current_user.id,
            old_endpoint=body.oldEndpoint,
            sub=body.subscription.model_dump(),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update push notification subscription",
        ) from exc
    return Response(status_code=status.HTTP_200_OK)


@router.delete("", status_code=status.HTTP_200_OK)
def unregister_push_subscription(
    endpoint: str = Body(..., min_length=1),
    current_user: CurrentUser = Depends(get_current_user),
    service: PushService = Depends(get_push_service),
) -> Response:
    try:
        service.unregister_subscription(
            user_id=current_user.id, endpoint=endpoint
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unregister push notification subscription",
        ) from exc
    return Response(status_code=status.HTTP_200_OK)
