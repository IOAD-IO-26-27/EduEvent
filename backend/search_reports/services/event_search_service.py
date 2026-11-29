import math
from datetime import datetime, timezone

from search_reports.models import Event
from search_reports.permissions import CurrentUser, IPermissions
from search_reports.repositories.event_search_repository import EventSearchRepository
from search_reports.schemas import (
    EventPage,
    EventSchema,
    EventSearchQuery,
    Location,
    PaginationSchema,
)


def toTimestamp(value: datetime | None) -> float | None:
    # w bazie TIMESTAMP bez strefy z czasem UTC, kontrakt chce sekund
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).timestamp()


class EventSearchService:

    def __init__(self, repository: EventSearchRepository, permissions: IPermissions):
        self._repository = repository
        self._permissions = permissions

    def search(self, query: EventSearchQuery, user: CurrentUser | None) -> EventPage:
        includeDrafts = self.canSeeDrafts(query, user)
        total = self._repository.count(query, includeDrafts)

        data = []
        # przy zerowym wyniku nie ma po co pytac bazy drugi raz
        if total > 0:
            events = self._repository.findPage(query, includeDrafts)
            data = [self.toEventSchema(event) for event in events]

        pagination = self.buildPagination(query.page, query.size, total)
        return EventPage(data=data, pagination=pagination)

    def canSeeDrafts(self, query: EventSearchQuery, user: CurrentUser | None) -> bool:
        # lista publiczna jest taka sama dla wszystkich, szkice pokazujemy
        # tylko przy filtrze po organizatorze (np. strona "moje wydarzenia")
        if user is None or query.organizerId is None:
            return False
        if query.organizerId == user.id:
            return True
        return self._permissions.hasPermission(user, "admin")

    def buildPagination(
        self, page: int, size: int, totalItems: int
    ) -> PaginationSchema:
        totalPages = math.ceil(totalItems / size)
        return PaginationSchema(
            page=page,
            size=size,
            totalItems=totalItems,
            totalPages=totalPages,
            hasNext=page < totalPages,
            hasPrevious=page > 1,
        )

    def toEventSchema(self, event: Event) -> EventSchema:
        # attendanceCode celowo pomijamy (regula 7)
        location = None
        if event.lat is not None and event.lon is not None:
            location = Location(lat=event.lat, lon=event.lon)

        return EventSchema(
            id=event.id,
            title=event.title,
            description=event.description,
            startTimestamp=toTimestamp(event.startTimestamp),
            endTimestamp=toTimestamp(event.endTimestamp),
            locationName=event.locationName,
            location=location,
            category=[category.name for category in event.categories],
            seating=event.seating,
            state=event.currentState,
            allowUnregistered=event.allowUnregistered,
            draft=event.draft,
            organizerUserId=event.creatorId,
        )
