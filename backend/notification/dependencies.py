import logging
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from core.database import get_db
from notification.interfaces import (
    CurrentUser,
    EventData,
    IMailGateway,
    IPermissions,
    IWebhookGateway,
)
from notification.repository import NotificationRepository
from notification.services.dispatcher_service import DispatcherService
from notification.services.notification_service import NotificationService
from notification.services.push_service import PushService
from notification.services.settings_service import SettingsService

logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)


class _DefaultMailGateway:
    """Domyślny adapter IMailGateway delegujący wysyłkę do Modułu 5."""

    def send_email(
        self,
        user_ids: list[int],
        subject: str,
        body: str,
        event_data: EventData | None = None,
    ) -> None:
        logger.info(
            "Delegated email to Module 5 (IMailGateway) for users=%s, subject=%r.",
            user_ids,
            subject,
        )


class _DefaultWebhookGateway:
    """Domyślny adapter IWebhookGateway delegujący webhooki do Modułu 5."""

    def trigger_webhook(
        self, event_type: str, payload: dict[str, Any]
    ) -> None:
        logger.info(
            "Delegated webhook to Module 5 (IWebhookGateway): type=%s.",
            event_type,
        )


_permissions_provider: IPermissions | None = None


def configure_permissions_provider(provider: IPermissions) -> None:
    """Pozwala podpiąć implementację IPermissions z Modułu 3 przy starcie aplikacji."""
    global _permissions_provider
    _permissions_provider = provider


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """Weryfikuje nagłówek Authorization: Bearer <JWT> na poziomie routerów."""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is missing or invalid",
        )

    if _permissions_provider is not None:
        return _permissions_provider.get_current_user(credentials.credentials)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Permissions provider (Module 3) is not configured",
    )


def get_notification_repository(
    db: Session = Depends(get_db),
) -> NotificationRepository:
    return NotificationRepository(db=db)


def get_mail_gateway() -> IMailGateway:
    return _DefaultMailGateway()


def get_webhook_gateway() -> IWebhookGateway:
    return _DefaultWebhookGateway()


def get_notification_service(
    repository: NotificationRepository = Depends(get_notification_repository),
) -> NotificationService:
    return NotificationService(repository=repository)


def get_push_service(
    repository: NotificationRepository = Depends(get_notification_repository),
) -> PushService:
    return PushService(repository=repository)


def get_settings_service(
    repository: NotificationRepository = Depends(get_notification_repository),
) -> SettingsService:
    return SettingsService(repository=repository)


def get_dispatcher_service(
    repository: NotificationRepository = Depends(get_notification_repository),
    mail_gateway: IMailGateway = Depends(get_mail_gateway),
    webhook_gateway: IWebhookGateway = Depends(get_webhook_gateway),
) -> DispatcherService:
    return DispatcherService(
        repository=repository,
        mail_gateway=mail_gateway,
        webhook_gateway=webhook_gateway,
    )
