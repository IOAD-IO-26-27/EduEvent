from abc import ABC, abstractmethod


class IWebhookGateway(ABC):
    @abstractmethod
    def dispatch_webhook(self, event_type: str, payload: dict) -> None:
        pass
