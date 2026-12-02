from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from core.database import get_db
from notification.integrations_m5 import load_module5_gateways
from notification.interfaces import (
    CurrentUser,
    IMailGateway,
    IPermissions,
    IWebhookGateway,
)
from notification.repository import NotificationRepository
from notification.services.dispatcher_service import DispatcherService
from notification.services.notification_service import NotificationService
from notification.services.push_service import PushService
from notification.services.settings_service import SettingsService

bearer_scheme = HTTPBearer(auto_error=False)

_permissions_provider: IPermissions | None = None
_mail_gateway: IMailGateway | None = None
_webhook_gateway: IWebhookGateway | None = None


def configure_permissions_provider(provider: IPermissions) -> None:
    """Pozwala podpiąć implementację IPermissions z Modułu 3 przy starcie aplikacji."""
    global _permissions_provider
    _permissions_provider = provider


def configure_mail_gateway(gateway: IMailGateway) -> None:
    """Pozwala ręcznie podpiąć implementację IMailGateway (Moduł 5)."""
    global _mail_gateway
    _mail_gateway = gateway


def configure_webhook_gateway(gateway: IWebhookGateway) -> None:
    """Pozwala ręcznie podpiąć implementację IWebhookGateway (Moduł 5)."""
    global _webhook_gateway
    _webhook_gateway = gateway


def _ensure_module5_gateways() -> tuple[IMailGateway, IWebhookGateway]:
    global _mail_gateway, _webhook_gateway
    if _mail_gateway is None or _webhook_gateway is None:
        loaded_mail, loaded_webhook = load_module5_gateways()
        if _mail_gateway is None:
            _mail_gateway = loaded_mail
        if _webhook_gateway is None:
            _webhook_gateway = loaded_webhook
    return _mail_gateway, _webhook_gateway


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
    mail_gateway, _ = _ensure_module5_gateways()
    return mail_gateway


def get_webhook_gateway() -> IWebhookGateway:
    _, webhook_gateway = _ensure_module5_gateways()
    return webhook_gateway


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
