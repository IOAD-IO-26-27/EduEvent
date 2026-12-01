from abc import ABC, abstractmethod

from integrations.common.models import EventData


class IMailGateway(ABC):
    @abstractmethod
    def sendEmail(self, recipient: str, subject: str, bodyHtml: str) -> None:
        pass

    @abstractmethod
    def sendPasswordResetEmail(self, email: str, resetToken: str) -> None:
        pass

    @abstractmethod
    def sendCalendarInviteEmail(
        self, recipient: str, subject: str, bodyHtml: str, event: EventData
    ) -> None:
        pass
