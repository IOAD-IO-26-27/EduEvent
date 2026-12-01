import logging

from integrations.calendar.interface import ICalendarSync
from integrations.common.models import EventData

logger = logging.getLogger(__name__)


class CalendarIntegrationService(ICalendarSync):
    def sync_event(self, user_id: int, event: EventData) -> None:
        logger.info(
            "sync_event(user_id=%s, event_id=%s) - jeszcze niezaimplementowane",
            user_id,
            event.event_id,
        )

    def remove_event(self, user_id: int, event_id: int) -> None:
        logger.info(
            "remove_event(user_id=%s, event_id=%s) - jeszcze niezaimplementowane",
            user_id,
            event_id,
        )
