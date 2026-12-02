from datetime import datetime

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Mapped, Session

from search_reports.models import Event, EventAttendance, LoginHistoryEntry, User
from search_reports.repositories.event_search_repository import toDateTime
from search_reports.schemas import AttendanceRow, DateRange, EventReport, SystemReport


class ReportRepository:

    def __init__(self, session: Session):
        self._session = session

    def findEvent(self, eventId: int) -> Event | None:
        # szkice i odwolane tez, raport ich nie pomija
        statement = select(Event).where(Event.id == eventId)
        return self._session.scalar(statement)

    def getEventStatistics(self, eventId: int) -> EventReport:
        active = EventAttendance.canceled.is_(False)
        attended = EventAttendance.joinTimestamp.is_not(None)
        # gosc bez konta = zapis bez user_id (ma wtedy imie i nazwisko)
        guest = EventAttendance.userId.is_(None)

        statement = (
            select(
                func.count().filter(active).label("totalRegistered"),
                func.count()
                .filter(active, EventAttendance.reserve.is_(True))
                .label("totalReserve"),
                func.count()
                .filter(EventAttendance.canceled.is_(True))
                .label("totalCanceled"),
                func.count().filter(attended).label("totalAttended"),
                func.count()
                .filter(attended, guest)
                .label("unregisteredGuestsAttended"),
            )
            .select_from(EventAttendance)
            .where(EventAttendance.eventId == eventId)
        )
        row = self._session.execute(statement).one()

        return EventReport(
            eventId=eventId,
            totalRegistered=row.totalRegistered,
            totalReserve=row.totalReserve,
            totalCanceled=row.totalCanceled,
            totalAttended=row.totalAttended,
            unregisteredGuestsAttended=row.unregisteredGuestsAttended,
        )

    def listAttendance(self, eventId: int) -> list[AttendanceRow]:
        # zapisany uzytkownik moze nie miec imienia w event_attendances, wtedy z users
        statement = (
            select(
                func.coalesce(EventAttendance.name, User.name).label("name"),
                func.coalesce(EventAttendance.surname, User.surname).label("surname"),
                User.username,
                EventAttendance.reserve,
                EventAttendance.canceled,
                EventAttendance.joinTimestamp.is_not(None).label("attended"),
            )
            .select_from(EventAttendance)
            .outerjoin(User, User.id == EventAttendance.userId)
            .where(EventAttendance.eventId == eventId)
            .order_by(EventAttendance.id)
        )

        rows = []
        for row in self._session.execute(statement):
            rows.append(
                AttendanceRow(
                    name=row.name,
                    surname=row.surname,
                    username=row.username,
                    reserve=row.reserve,
                    canceled=row.canceled,
                    attended=row.attended,
                )
            )
        return rows

    def getSystemStatistics(self, range: DateRange) -> SystemReport:
        # definicje metryk od architektow. Okres filtruja po roznych tabelach
        # i kolumnach, wiec kazda to osobne podzapytanie, a do bazy idzie jeden SELECT
        users = select(func.count()).select_from(User)
        # liczba kont na koniec okresu, poczatek okresu nie ma znaczenia
        if range.endDate is not None:
            users = users.where(User.createTimestamp <= toDateTime(range.endDate))

        activeUsers = select(func.count(LoginHistoryEntry.userId.distinct())).where(
            LoginHistoryEntry.success.is_(True),
            *self._inPeriod(LoginHistoryEntry.timestamp, range),
        )

        # szkice i odwolane tez sie licza
        events = (
            select(func.count())
            .select_from(Event)
            .where(*self._inPeriod(Event.startTimestamp, range))
        )
        publishedEvents = events.where(Event.draft.is_(False))

        registrations = (
            select(func.count())
            .select_from(EventAttendance)
            .where(
                EventAttendance.canceled.is_(False),
                *self._inPeriod(EventAttendance.registerTimestamp, range),
            )
        )
        attendances = (
            select(func.count())
            .select_from(EventAttendance)
            .where(
                EventAttendance.joinTimestamp.is_not(None),
                *self._inPeriod(EventAttendance.joinTimestamp, range),
            )
        )

        statement = select(
            users.scalar_subquery().label("totalUsers"),
            activeUsers.scalar_subquery().label("activeUsers"),
            events.scalar_subquery().label("totalEvents"),
            publishedEvents.scalar_subquery().label("publishedEvents"),
            registrations.scalar_subquery().label("totalRegistrations"),
            attendances.scalar_subquery().label("totalAttendances"),
        )
        row = self._session.execute(statement).one()

        return SystemReport(
            totalUsers=row.totalUsers,
            activeUsers=row.activeUsers,
            totalEvents=row.totalEvents,
            publishedEvents=row.publishedEvents,
            totalRegistrations=row.totalRegistrations,
            totalAttendances=row.totalAttendances,
        )

    def _inPeriod(
        self, column: Mapped[datetime | None], range: DateRange
    ) -> list[ColumnElement[bool]]:
        # granice wlacznie, brak daty = bez tego warunku. Wiersz z NULL w kolumnie
        # (szkic bez daty, zapis bez register_timestamp) liczy sie tylko bez dat
        conditions = []
        if range.startDate is not None:
            conditions.append(column >= toDateTime(range.startDate))
        if range.endDate is not None:
            conditions.append(column <= toDateTime(range.endDate))
        return conditions
