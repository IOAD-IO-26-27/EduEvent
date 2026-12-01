from abc import ABC, abstractmethod


class IWebhookGateway(ABC):
    @abstractmethod
    def dispatchWebhook(self, event_type: str, payload: dict) -> None:
        pass
