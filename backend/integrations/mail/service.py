import logging
from urllib.parse import urlencode

from integrations import config
from integrations.common.background import run_in_background
from integrations.common.retry_policy import RetryPolicy
from integrations.ical.generator import ICalGeneratorService
from integrations.common.models import EventData
from integrations.mail.interface import IMailGateway
from integrations.mail.models import Attachment, EmailMessage
from integrations.mail.smtp_gateway import SMTPGateway
from integrations.mail.templates import password_reset_html

logger = logging.getLogger(__name__)


class EmailService(IMailGateway):
    def __init__(
        self,
        smtp_gateway: SMTPGateway,
        ical_generator: ICalGeneratorService,
        retry_policy: RetryPolicy,
        frontend_base_url: str,
    ):
        self.smtp_gateway = smtp_gateway
        self.ical_generator = ical_generator
        self.retry_policy = retry_policy
        self.frontend_base_url = frontend_base_url.rstrip("/")

    def send_email(self, recipient: str, subject: str, body_html: str) -> None:
        msg = EmailMessage(
            recipient_email=recipient, subject=subject, body_html=body_html
        )
        self._send_in_background(msg)

    def send_password_reset_email(self, email: str, reset_token: str) -> None:
        msg = self._build_password_reset_email(email, reset_token)
        self._send_in_background(msg)

    def send_calendar_invite_email(
        self, recipient: str, subject: str, body_html: str, event: EventData
    ) -> None:
        run_in_background(
            self._send_calendar_invite, recipient, subject, body_html, event
        )

    def _build_password_reset_email(self, email: str, reset_token: str) -> EmailMessage:
        query = urlencode({"token": reset_token})
        reset_link = f"{self.frontend_base_url}{config.PASSWORD_RESET_PATH}?{query}"
        return EmailMessage(
            recipient_email=email,
            subject="EduEvent - reset hasła",
            body_html=password_reset_html(reset_link),
        )

    def _send_calendar_invite(
        self, recipient: str, subject: str, body_html: str, event: EventData
    ) -> None:
        ics_content = self.ical_generator.generate_ics_file(event)
        attachment = Attachment(
            file_name="invite.ics", mime_type="text/calendar", content=ics_content
        )
        msg = EmailMessage(
            recipient_email=recipient,
            subject=subject,
            body_html=body_html,
            attachments=[attachment],
        )
        self._send_with_retry(msg)

    def _send_in_background(self, msg: EmailMessage) -> None:
        run_in_background(self._send_with_retry, msg)

    def _send_with_retry(self, msg: EmailMessage) -> None:
        self.retry_policy.execute(lambda: self.smtp_gateway.send(msg))
        logger.info("Email '%s' sent (%s)", msg.subject, msg.message_id)
