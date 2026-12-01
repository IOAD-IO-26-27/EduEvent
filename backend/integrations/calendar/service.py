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
        tokenManager: OAuthTokenManager,
        calendarProviders: dict[str, ICalendarProvider],
        retryPolicy: RetryPolicy,
    ):
        self.repository = repository
        self.tokenManager = tokenManager
        self.calendarProviders = calendarProviders
        self.retryPolicy = retryPolicy

    def syncEvent(self, userId: int, event: EventData) -> None:
        for provider in self.calendarProviders:
            runInBackground(self.syncWithProvider, userId, event, provider)

    def removeEvent(self, userId: int, eventId: int) -> None:
        for provider in self.calendarProviders:
            runInBackground(self.removeFromProvider, userId, eventId, provider)

    def syncWithProvider(self, userId: int, event: EventData, provider: str) -> None:
        if not self.tokenManager.isConnected(provider, userId):
            return

        task = self.repository.findByEventAndUser(event.eventId, userId, provider)
        if task is None:
            task = CalendarSyncTask(
                userId=userId, eventId=event.eventId, provider=provider
            )
        task.syncStatus = "PENDING"
        task.attempts = 0

        try:
            accessToken = self.tokenManager.getAccessToken(provider, userId)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        if accessToken is None:
            self.finishWithError(task, "NO_VALID_TOKEN")
            return

        client = self.calendarProviders[provider]

        def sendOnce():
            task.attempts = task.attempts + 1
            if task.externalEventId is not None:
                try:
                    client.updateEvent(accessToken, task.externalEventId, event)
                    return
                except EventNotFoundError:
                    logger.info(
                        f"Event {task.externalEventId} was deleted in {provider}, creating it again"
                    )
            task.externalEventId = client.createEvent(accessToken, event)

        try:
            self.retryPolicy.execute(sendOnce)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        task.markAsSynced(task.externalEventId)
        self.repository.saveTask(task)
        logger.info(f"Event {event.eventId} synced to {provider} for user {userId}")

    def removeFromProvider(self, userId: int, eventId: int, provider: str) -> None:
        task = self.repository.findByEventAndUser(eventId, userId, provider)
        if task is None:
            return

        if task.externalEventId is None:
            self.repository.deleteTask(task)
            return

        try:
            accessToken = self.tokenManager.getAccessToken(provider, userId)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        if accessToken is None:
            self.finishWithError(task, "NO_VALID_TOKEN")
            return

        client = self.calendarProviders[provider]
        task.attempts = 0

        def deleteOnce():
            task.attempts = task.attempts + 1
            client.deleteEvent(accessToken, task.externalEventId)

        try:
            self.retryPolicy.execute(deleteOnce)
        except IntegrationError as error:
            self.finishWithError(task, str(error))
            return

        self.repository.deleteTask(task)
        logger.info(f"Event {eventId} removed from {provider} for user {userId}")

    def finishWithError(self, task: CalendarSyncTask, error: str) -> None:
        task.markAsFailed(error)
        self.repository.saveTask(task)
        logger.warning(
            f"Calendar sync of event {task.eventId} for user {task.userId} ({task.provider}) failed: {error}"
        )
