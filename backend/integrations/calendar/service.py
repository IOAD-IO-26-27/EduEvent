import logging

from integrations.calendar.clients.base import ICalendarProvider
from integrations.calendar.interface import ICalendarSync
from integrations.calendar.models import CalendarSyncTask
from integrations.calendar.repository import CalendarSyncRepository
from integrations.common.background import runInBackground
from integrations.common.errors import EventNotFoundError, IntegrationError
from integrations.common.models import EventData
from integrations.common.retry_policy import RetryPolicy
from integrations.oauth.token_manager import OAuthTokenManager

logger = logging.getLogger(__name__)


class CalendarIntegrationService(ICalendarSync):
    def __init__(
        self,
        repository: CalendarSyncRepository,
        token_manager: OAuthTokenManager,
        calendar_providers: dict[str, ICalendarProvider],
        retry_policy: RetryPolicy,
    ):
        self.repository = repository
        self.token_manager = token_manager
        self.calendar_providers = calendar_providers
        self.retry_policy = retry_policy

    def syncEvent(self, user_id: int, event: EventData) -> None:
        for provider in self.calendar_providers:
            runInBackground(self.syncWithProvider, user_id, event, provider)

    def removeEvent(self, user_id: int, event_id: int) -> None:
        for provider in self.calendar_providers:
            runInBackground(self.removeFromProvider, user_id, event_id, provider)

    def syncWithProvider(self, user_id: int, event: EventData, provider: str) -> None:
        if not self.token_manager.isConnected(provider, user_id):
            return

        task = self.repository.findByEventAndUser(event.event_id, user_id, provider)
        if task is None:
            task = CalendarSyncTask(
                user_id=user_id, event_id=event.event_id, provider=provider
            )
        task.sync_status = "PENDING"
        task.attempts = 0

        try:
            access_token = self.token_manager.getAccessToken(provider, user_id)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        if access_token is None:
            self.finishWithError(task, "NO_VALID_TOKEN")
            return

        client = self.calendar_providers[provider]

        def sendOnce():
            task.attempts = task.attempts + 1
            if task.external_event_id is not None:
                try:
                    client.updateEvent(access_token, task.external_event_id, event)
                    return
                except EventNotFoundError:
                    logger.info(
                        f"Event {task.external_event_id} was deleted in {provider}, creating it again"
                    )
            task.external_event_id = client.createEvent(access_token, event)

        try:
            self.retry_policy.execute(sendOnce)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        task.markAsSynced(task.external_event_id)
        self.repository.saveTask(task)
        logger.info(f"Event {event.event_id} synced to {provider} for user {user_id}")

    def removeFromProvider(self, user_id: int, event_id: int, provider: str) -> None:
        task = self.repository.findByEventAndUser(event_id, user_id, provider)
        if task is None:
            return

        if task.external_event_id is None:
            self.repository.deleteTask(task)
            return

        try:
            access_token = self.token_manager.getAccessToken(provider, user_id)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        if access_token is None:
            self.finishWithError(task, "NO_VALID_TOKEN")
            return

        client = self.calendar_providers[provider]
        task.attempts = 0

        def deleteOnce():
            task.attempts = task.attempts + 1
            client.deleteEvent(access_token, task.external_event_id)

        try:
            self.retry_policy.execute(deleteOnce)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        self.repository.deleteTask(task)
        logger.info(f"Event {event_id} removed from {provider} for user {user_id}")

    def finishWithError(self, task: CalendarSyncTask, error: str) -> None:
        task.markAsFailed(error)
        self.repository.saveTask(task)
        logger.warning(
            f"Calendar sync of event {task.event_id} for user {task.user_id} ({task.provider}) failed: {error}"
        )
