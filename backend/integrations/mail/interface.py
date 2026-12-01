from abc import ABC, abstractmethod

from integrations.common.models import EventData


class IMailGateway(ABC):
    @abstractmethod
    def sendEmail(self, recipient: str, subject: str, body_html: str) -> None:
        pass

    @abstractmethod
    def sendPasswordResetEmail(self, email: str, reset_token: str) -> None:
        pass

    @abstractmethod
    def sendCalendarInviteEmail(
        self, recipient: str, subject: str, body_html: str, event: EventData
    ) -> None:
        pass
