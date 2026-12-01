from integrations import config
from integrations.calendar.interface import ICalendarSync
from integrations.calendar.service import CalendarIntegrationService
from integrations.common.retry_policy import RetryPolicy
from integrations.ical.generator import ICalGeneratorService
from integrations.mail.interface import IMailGateway
from integrations.mail.service import EmailService
from integrations.mail.smtp_gateway import SMTPGateway
from integrations.webhooks.interface import IWebhookGateway
from integrations.webhooks.service import WebhookService

calendar_sync = CalendarIntegrationService()

mail_gateway = EmailService(
    smtp_gateway=SMTPGateway(
        host=config.SMTP_HOST,
        port=config.SMTP_PORT,
        username=config.SMTP_USERNAME,
        password=config.SMTP_PASSWORD,
        sender=config.SMTP_FROM,
        timeout=config.HTTP_TIMEOUT_SECONDS,
    ),
    ical_generator=ICalGeneratorService(),
    retry_policy=RetryPolicy(),
    frontend_base_url=config.FRONTEND_BASE_URL,
)

webhook_gateway = WebhookService()


def get_calendar_sync() -> ICalendarSync:
    return calendar_sync


def get_mail_gateway() -> IMailGateway:
    return mail_gateway


def get_webhook_gateway() -> IWebhookGateway:
    return webhook_gateway
