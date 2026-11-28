from datetime import datetime, timezone

from sqlalchemy import ColumnElement, case, func, or_, select
from sqlalchemy.orm import Session, selectinload, with_expression

from search_reports.models import Event, EventAttendance, EventCategory
from search_reports.schemas import EventSearchQuery, SortField, SortOrder

SORT_COLUMNS = {
    SortField.startTimestamp: Event.startTimestamp,
    SortField.title: Event.title,
    SortField.seating: Event.seating,
}

# Postgres nie ma domyslnie slownika polskiego, wiec 'simple' - bez odmiany slow,
# ale wielkosc liter nie ma znaczenia
SEARCH_LANGUAGE = "simple"


def toDateTime(seconds: float) -> datetime:
    # w bazie TIMESTAMP bez strefy, trzymamy w nim czas UTC (tak samo jak M3)
    return datetime.fromtimestamp(seconds, timezone.utc).replace(tzinfo=None)


class EventSearchRepository:

    def __init__(self, session: Session):
        self._session = session

    def count(self, query: EventSearchQuery, includeDrafts: bool) -> int:
        statement = (
            select(func.count())
            .select_from(Event)
            .where(*self._buildConditions(query, includeDrafts))
        )
        return self._session.scalar(statement)

    def findPage(self, query: EventSearchQuery, includeDrafts: bool) -> list[Event]:
        sortColumn = SORT_COLUMNS[query.sortBy]
        if query.sortOrder == SortOrder.desc:
            sortColumn = sortColumn.desc()

        # location to geography, ST_X/ST_Y dzialaja na geometry (X = lon, Y = lat)
        point = func.geometry(Event.location)

        statement = (
            select(Event)
            .where(*self._buildConditions(query, includeDrafts))
            .options(
                selectinload(Event.categories),
                with_expression(Event.currentState, self._stateExpression()),
                with_expression(Event.lat, func.ST_Y(point)),
                with_expression(Event.lon, func.ST_X(point)),
            )
            # id jako drugi klucz, zeby przy rownych wartosciach strony sie nie mieszaly
            .order_by(sortColumn, Event.id)
            .offset((query.page - 1) * query.size)
            .limit(query.size)
        )
        return list(self._session.scalars(statement))

    def _buildConditions(
        self, query: EventSearchQuery, includeDrafts: bool
    ) -> list[ColumnElement[bool]]:
        # wspolne dla count i findPage, inaczej totalItems nie zgadzaloby sie ze strona
        conditions = [Event.state != "canceled"]
        if not includeDrafts:
            conditions.append(Event.draft.is_(False))

        if query.search:
            text = Event.title + " " + func.coalesce(Event.description, "")
            document = func.to_tsvector(SEARCH_LANGUAGE, text)
            words = func.plainto_tsquery(SEARCH_LANGUAGE, query.search)
            conditions.append(document.bool_op("@@")(words))

        if query.category:
            # wystarczy, ze wydarzenie ma jedna z podanych kategorii
            conditions.append(
                Event.categories.any(EventCategory.name.in_(query.category))
            )

        if query.organizerId is not None:
            conditions.append(Event.creatorId == query.organizerId)

        if query.startDate is not None:
            conditions.append(Event.startTimestamp >= toDateTime(query.startDate))
        if query.endDate is not None:
            conditions.append(Event.endTimestamp <= toDateTime(query.endDate))

        if query.availableOnly:
            # miejsca zajmuja tylko zapisani z listy glownej, bez rezerwy i rezygnacji
            taken = (
                select(func.count(EventAttendance.id))
                .where(
                    EventAttendance.eventId == Event.id,
                    EventAttendance.reserve.is_(False),
                    EventAttendance.canceled.is_(False),
                )
                .scalar_subquery()
            )
            conditions.append(or_(Event.seating.is_(None), Event.seating > taken))

        return conditions

    def _stateExpression(self) -> ColumnElement[str]:
        # odwolanych tu nie ma (odfiltrowane), reszte liczymy z dat wzgledem teraz (UTC).
        # Szkic bez dat zostaje przy wartosci z kolumny
        now = func.timezone("UTC", func.now())
        return case(
            (Event.startTimestamp > now, "upcoming"),
            (Event.endTimestamp > now, "active"),
            (Event.endTimestamp <= now, "complete"),
            else_=Event.state,
        )
