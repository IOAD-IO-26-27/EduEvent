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

oauthRepository = OAuthTokenRepository()
oauthTokenManager = OAuthTokenManager(oauthRepository)

calendarSync = CalendarIntegrationService(
    repository=CalendarSyncRepository(),
    tokenManager=oauthTokenManager,
    calendarProviders={
        "google": GoogleCalendarClient(),
        "microsoft": OutlookCalendarClient(),
    },
    retryPolicy=RetryPolicy(),
)

smtpGateway = SMTPGateway(
    host=config.SMTP_HOST,
    port=config.SMTP_PORT,
    username=config.SMTP_USERNAME,
    password=config.SMTP_PASSWORD,
    sender=config.SMTP_FROM,
    timeout=config.HTTP_TIMEOUT_SECONDS,
)

mailGateway = EmailService(
    smtpGateway=smtpGateway,
    icalGenerator=ICalGeneratorService(),
    retryPolicy=RetryPolicy(),
    frontendBaseUrl=config.FRONTEND_BASE_URL,
)

webhookGateway = WebhookService(
    repository=WebhookRepository(),
    retryPolicy=RetryPolicy(),
    targetUrls=config.WEBHOOK_URLS,
    timeout=config.HTTP_TIMEOUT_SECONDS,
)
