from sqlalchemy import func, select
from sqlalchemy.orm import Session

from search_reports.models import Event, EventAttendance, User
from search_reports.schemas import AttendanceRow, EventReport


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
