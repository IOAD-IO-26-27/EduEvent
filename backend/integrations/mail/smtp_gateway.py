import email.message

from integrations.common.errors import IntegrationError
from integrations.mail.models import EmailMessage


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
        pass

    def _build_mime(self, msg: EmailMessage) -> email.message.EmailMessage:
        pass

    def _map_error(self, error: Exception) -> IntegrationError:
        pass
