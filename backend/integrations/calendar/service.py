import logging

from integrations.calendar.interface import ICalendarSync
from integrations.common.models import EventData

logger = logging.getLogger(__name__)


class CalendarIntegrationService(ICalendarSync):
    def sync_event(self, user_id: int, event: EventData) -> None:
        logger.info(
            f"sync_event user_id={user_id} event_id={event.event_id} - jeszcze niezaimplementowane"
        )

    def remove_event(self, user_id: int, event_id: int) -> None:
        logger.info(
            f"remove_event user_id={user_id} event_id={event_id} - jeszcze niezaimplementowane"
        )
