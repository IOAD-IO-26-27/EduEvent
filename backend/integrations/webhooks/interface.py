from abc import ABC, abstractmethod


class IWebhookGateway(ABC):
    @abstractmethod
    def dispatchWebhook(self, eventType: str, payload: dict) -> None:
        pass
