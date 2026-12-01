from integrations.common.retry_policy import RetryPolicy
from integrations.ical.generator import ICalGeneratorService
from integrations.common.models import EventData
from integrations.mail.interface import IMailGateway
from integrations.mail.models import EmailMessage
from integrations.mail.smtp_gateway import SMTPGateway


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
        self.frontend_base_url = frontend_base_url

    def send_email(self, recipient: str, subject: str, body_html: str) -> None:
        pass

    def send_password_reset_email(self, email: str, reset_token: str) -> None:
        pass

    def send_calendar_invite_email(
        self, recipient: str, subject: str, body_html: str, event: EventData
    ) -> None:
        pass

    def _build_password_reset_email(self, email: str, reset_token: str) -> EmailMessage:
        pass

    def _send_in_background(self, msg: EmailMessage) -> None:
        pass
