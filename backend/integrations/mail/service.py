import logging
from urllib.parse import urlencode

from integrations import config
from integrations.common.background import runInBackground
from integrations.common.models import EventData
from integrations.common.retry_policy import RetryPolicy
from integrations.ical.generator import ICalGeneratorService
from integrations.mail.interface import IMailGateway
from integrations.mail.models import Attachment, EmailMessage
from integrations.mail.smtp_gateway import SMTPGateway
from integrations.mail.templates import passwordResetHtml

logger = logging.getLogger(__name__)


class EmailService(IMailGateway):
    def __init__(
        self,
        smtpGateway: SMTPGateway,
        icalGenerator: ICalGeneratorService,
        retryPolicy: RetryPolicy,
        frontendBaseUrl: str,
    ):
        self.smtpGateway = smtpGateway
        self.icalGenerator = icalGenerator
        self.retryPolicy = retryPolicy
        self.frontendBaseUrl = frontendBaseUrl.rstrip("/")

    def sendEmail(self, recipient: str, subject: str, bodyHtml: str) -> None:
        msg = EmailMessage(recipientEmail=recipient, subject=subject, bodyHtml=bodyHtml)
        runInBackground(self._send, msg)

    def sendPasswordResetEmail(self, email: str, resetToken: str) -> None:
        msg = self._buildPasswordResetEmail(email, resetToken)
        runInBackground(self._send, msg)

    def sendCalendarInviteEmail(
        self, recipient: str, subject: str, bodyHtml: str, event: EventData
    ) -> None:
        runInBackground(self._sendCalendarInvite, recipient, subject, bodyHtml, event)

    def _buildPasswordResetEmail(self, email: str, resetToken: str) -> EmailMessage:
        query = urlencode({"token": resetToken})
        resetLink = f"{self.frontendBaseUrl}{config.PASSWORD_RESET_PATH}?{query}"
        return EmailMessage(
            recipientEmail=email,
            subject="EduEvent - reset hasła",
            bodyHtml=passwordResetHtml(resetLink),
        )

    def _sendCalendarInvite(
        self, recipient: str, subject: str, bodyHtml: str, event: EventData
    ) -> None:
        icsContent = self.icalGenerator.generateICSFile(event)
        attachment = Attachment(
            fileName="invite.ics", mimeType="text/calendar", content=icsContent
        )
        msg = EmailMessage(
            recipientEmail=recipient,
            subject=subject,
            bodyHtml=bodyHtml,
            attachments=[attachment],
        )
        self._send(msg)

    def _send(self, msg: EmailMessage) -> None:
        self.retryPolicy.execute(self.smtpGateway.send, msg)
        logger.info("Email '%s' sent (%s)", msg.subject, msg.messageId)
