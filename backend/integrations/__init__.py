from integrations.calendar.interface import ICalendarSync
from integrations.common.models import EventData, Provider
from integrations.dependencies import (
    get_calendar_sync,
    get_mail_gateway,
    get_webhook_gateway,
)
from integrations.mail.interface import IMailGateway
from integrations.router import router
from integrations.webhooks.interface import IWebhookGateway
