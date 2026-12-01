import logging

from integrations.calendar.clients.base import ICalendarProvider
from integrations.calendar.interface import ICalendarSync
from integrations.calendar.models import CalendarSyncTask
from integrations.calendar.repository import CalendarSyncRepository
from integrations.common.background import run_in_background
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

    def sync_event(self, user_id: int, event: EventData) -> None:
        for provider in self.calendar_providers:
            run_in_background(self.sync_with_provider, user_id, event, provider)

    def remove_event(self, user_id: int, event_id: int) -> None:
        for provider in self.calendar_providers:
            run_in_background(self.remove_from_provider, user_id, event_id, provider)

    def sync_with_provider(self, user_id: int, event: EventData, provider: str) -> None:
        if not self.token_manager.is_connected(provider, user_id):
            return

        task = self.repository.find_by_event_and_user(event.event_id, user_id, provider)
        if task is None:
            task = CalendarSyncTask(
                user_id=user_id, event_id=event.event_id, provider=provider
            )
        task.sync_status = "PENDING"
        task.attempts = 0

        try:
            access_token = self.token_manager.get_access_token(provider, user_id)
        except IntegrationError as error:
            self.finish_with_error(task, str(error))
            return

        if access_token is None:
            self.finish_with_error(task, "NO_VALID_TOKEN")
            return

        client = self.calendar_providers[provider]

        def send_once():
            task.attempts = task.attempts + 1
            if task.external_event_id is not None:
                try:
                    client.update_event(access_token, task.external_event_id, event)
                    return
                except EventNotFoundError:
                    logger.info(
                        f"Event {task.external_event_id} was deleted in {provider}, creating it again"
                    )
            task.external_event_id = client.create_event(access_token, event)

        try:
            self.retry_policy.execute(send_once)
        except IntegrationError as error:
            self.finish_with_error(task, str(error))
            return

        task.mark_as_synced(task.external_event_id)
        self.repository.save_task(task)
        logger.info(f"Event {event.event_id} synced to {provider} for user {user_id}")

    def remove_from_provider(self, user_id: int, event_id: int, provider: str) -> None:
        task = self.repository.find_by_event_and_user(event_id, user_id, provider)
        if task is None:
            return

        if task.external_event_id is None:
            self.repository.delete_task(task)
            return

        try:
            access_token = self.token_manager.get_access_token(provider, user_id)
        except IntegrationError as error:
            self.finish_with_error(task, str(error))
            return

        if access_token is None:
            self.finish_with_error(task, "NO_VALID_TOKEN")
            return

        client = self.calendar_providers[provider]
        task.attempts = 0

        def delete_once():
            task.attempts = task.attempts + 1
            client.delete_event(access_token, task.external_event_id)

        try:
            self.retry_policy.execute(delete_once)
        except IntegrationError as error:
            self.finish_with_error(task, str(error))
            return

        self.repository.delete_task(task)
        logger.info(f"Event {event_id} removed from {provider} for user {user_id}")

    def finish_with_error(self, task: CalendarSyncTask, error: str) -> None:
        task.mark_as_failed(error)
        self.repository.save_task(task)
        logger.warning(
            f"Calendar sync of event {task.event_id} for user {task.user_id} ({task.provider}) failed: {error}"
        )
