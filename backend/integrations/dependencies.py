from integrations import config
from integrations.calendar.clients.google import GoogleCalendarClient
from integrations.calendar.clients.outlook import OutlookCalendarClient
from integrations.calendar.repository import CalendarSyncRepository
from integrations.calendar.service import CalendarIntegrationService
from integrations.common.retry_policy import RetryPolicy
from integrations.ical.generator import ICalGeneratorService
from integrations.mail.service import EmailService
from integrations.mail.smtp_gateway import SMTPGateway
from integrations.oauth.repository import OAuthTokenRepository
from integrations.oauth.token_manager import OAuthTokenManager
from integrations.webhooks.repository import WebhookRepository
from integrations.webhooks.service import WebhookService

oauth_repository = OAuthTokenRepository()
oauth_token_manager = OAuthTokenManager(oauth_repository)

calendar_sync = CalendarIntegrationService(
    repository=CalendarSyncRepository(),
    token_manager=oauth_token_manager,
    calendar_providers={
        "google": GoogleCalendarClient(),
        "microsoft": OutlookCalendarClient(),
    },
    retry_policy=RetryPolicy(),
)

smtp_gateway = SMTPGateway(
    host=config.SMTP_HOST,
    port=config.SMTP_PORT,
    username=config.SMTP_USERNAME,
    password=config.SMTP_PASSWORD,
    sender=config.SMTP_FROM,
    timeout=config.HTTP_TIMEOUT_SECONDS,
)

mail_gateway = EmailService(
    smtp_gateway=smtp_gateway,
    ical_generator=ICalGeneratorService(),
    retry_policy=RetryPolicy(),
    frontend_base_url=config.FRONTEND_BASE_URL,
)

webhook_gateway = WebhookService(
    repository=WebhookRepository(),
    retry_policy=RetryPolicy(),
    target_urls=config.WEBHOOK_URLS,
    timeout=config.HTTP_TIMEOUT_SECONDS,
)
