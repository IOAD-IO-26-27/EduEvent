import email.message
import smtplib
import ssl
from email.utils import make_msgid

from integrations.common.errors import IntegrationError, PermanentError, TransientError
from integrations.mail.models import EmailMessage

SSL_PORT = 465


class SMTPGateway:
    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        sender: str,
        timeout: float = 10,
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.sender = sender
        self.timeout = timeout

    def send(self, msg: EmailMessage) -> None:
        if self.host == "" or self.sender == "":
            raise PermanentError("SMTP is not configured (SMTP_HOST or SMTP_FROM)")
        mime = self._build_mime(msg)
        try:
            with self._connect() as server:
                try:
                    server.login(self.username, self.password)
                except smtplib.SMTPServerDisconnected:
                    raise PermanentError(
                        "SMTP login failed (wrong username or password?)"
                    )
                server.send_message(mime)
        except PermanentError:
            raise
        except Exception as error:
            raise self._map_error(error)
        msg.is_sent = True

    def _connect(self) -> smtplib.SMTP:
        context = ssl.create_default_context()
        if self.port == SSL_PORT:
            server = smtplib.SMTP_SSL(
                self.host, self.port, timeout=self.timeout, context=context
            )
        else:
            server = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
            try:
                server.starttls(context=context)
            except Exception:
                server.close()
                raise
        return server

    def _build_mime(self, msg: EmailMessage) -> email.message.EmailMessage:
        msg.message_id = make_msgid(domain="eduevent")
        mime = email.message.EmailMessage()
        mime["Message-ID"] = msg.message_id
        mime["From"] = self.sender
        mime["To"] = msg.recipient_email
        mime["Subject"] = msg.subject
        mime.set_content(msg.body_html, subtype="html")

        for attachment in msg.attachments:
            maintype, subtype = attachment.mime_type.split("/")
            params = None
            if maintype == "text":
                params = {"charset": "utf-8"}
            mime.add_attachment(
                attachment.content,
                maintype=maintype,
                subtype=subtype,
                filename=attachment.file_name,
                params=params,
            )

        return mime

    def _map_error(self, error: Exception) -> IntegrationError:
        if isinstance(error, smtplib.SMTPAuthenticationError):
            return PermanentError(f"SMTP authentication failed: {error}")
        if isinstance(error, smtplib.SMTPNotSupportedError):
            return PermanentError(f"SMTP server does not support TLS: {error}")
        if isinstance(error, ssl.SSLError):
            return PermanentError(f"TLS error: {error}")
        if isinstance(error, smtplib.SMTPRecipientsRefused):
            return PermanentError(f"Recipient refused: {error}")
        if isinstance(error, smtplib.SMTPResponseException):
            if 400 <= error.smtp_code < 500:
                return TransientError(f"SMTP temporary error: {error}")
            return PermanentError(f"SMTP error: {error}")
        if isinstance(error, OSError):
            return TransientError(f"SMTP connection error: {error}")
        return PermanentError(f"Unexpected SMTP error: {error}")
