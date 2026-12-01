from abc import ABC, abstractmethod

from integrations.common.models import EventData


class IMailGateway(ABC):
    @abstractmethod
    def send_email(self, recipient: str, subject: str, body_html: str) -> None:
        pass

    @abstractmethod
    def send_password_reset_email(self, email: str, reset_token: str) -> None:
        pass

    @abstractmethod
    def send_calendar_invite_email(
        self, recipient: str, subject: str, body_html: str, event: EventData
    ) -> None:
        pass
