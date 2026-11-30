from types import SimpleNamespace

from sqlalchemy.dialects import postgresql

from search_reports.repositories.report_repository import ReportRepository
from search_reports.schemas import AttendanceRow, EventReport


class FakeResult:

    def __init__(self, rows):
        self._rows = rows

    def one(self):
        return self._rows[0]

    def __iter__(self):
        return iter(self._rows)


class FakeSession:
    # zapamietuje zapytanie i oddaje przygotowane wiersze zamiast bazy

    def __init__(self, rows=None, scalarValue=None):
        self.statement = None
        self._rows = rows or []
        self._scalarValue = scalarValue

    def scalar(self, statement):
        self.statement = statement
        return self._scalarValue

    def execute(self, statement):
        self.statement = statement
        return FakeResult(self._rows)


def compileSql(statement):
    return statement.compile(dialect=postgresql.dialect())


def statisticsRow():
    return SimpleNamespace(
        totalRegistered=12,
        totalReserve=2,
        totalCanceled=3,
        totalAttended=9,
        unregisteredGuestsAttended=1,
    )


def test_find_event_by_id():
    event = SimpleNamespace(id=4)
    session = FakeSession(scalarValue=event)

    found = ReportRepository(session).findEvent(4)
    compiled = compileSql(session.statement)

    assert found is event
    assert "WHERE events.id = " in str(compiled)
    assert 4 in compiled.params.values()


def test_find_event_does_not_hide_drafts_or_canceled():
    session = FakeSession()

    found = ReportRepository(session).findEvent(4)
    where = str(compileSql(session.statement)).split("WHERE", 1)[1]

    assert found is None
    assert "draft" not in where
    assert "state" not in where


def test_find_event_never_reads_attendance_code():
    session = FakeSession()
    ReportRepository(session).findEvent(4)

    assert "attendance_code" not in str(compileSql(session.statement))


def test_event_statistics_mapped_to_report():
    session = FakeSession(rows=[statisticsRow()])

    report = ReportRepository(session).getEventStatistics(7)

    assert report == EventReport(
        eventId=7,
        totalRegistered=12,
        totalReserve=2,
        totalCanceled=3,
        totalAttended=9,
        unregisteredGuestsAttended=1,
    )


def test_event_statistics_counted_in_one_query():
    session = FakeSession(rows=[statisticsRow()])
    ReportRepository(session).getEventStatistics(7)
    compiled = compileSql(session.statement)
    sql = str(compiled)

    assert sql.count("count(*) FILTER (WHERE") == 5
    assert "FROM event_attendances" in sql
    assert "WHERE event_attendances.event_id = " in sql
    assert 7 in compiled.params.values()


def test_event_statistics_counter_definitions():
    session = FakeSession(rows=[statisticsRow()])
    ReportRepository(session).getEventStatistics(7)
    sql = str(compileSql(session.statement))

    assert (
        "count(*) FILTER (WHERE event_attendances.canceled IS false) "
        'AS "totalRegistered"' in sql
    )
    assert (
        "count(*) FILTER (WHERE event_attendances.canceled IS false "
        'AND event_attendances.reserve IS true) AS "totalReserve"' in sql
    )
    assert (
        "count(*) FILTER (WHERE event_attendances.canceled IS true) "
        'AS "totalCanceled"' in sql
    )
    assert (
        "count(*) FILTER (WHERE event_attendances.join_timestamp IS NOT NULL) "
        'AS "totalAttended"' in sql
    )
    assert (
        "count(*) FILTER (WHERE event_attendances.join_timestamp IS NOT NULL "
        'AND event_attendances.user_id IS NULL) AS "unregisteredGuestsAttended"' in sql
    )


def test_list_attendance_maps_rows():
    guest = SimpleNamespace(
        name="Jan",
        surname="Kowalski",
        username=None,
        reserve=False,
        canceled=False,
        attended=True,
    )
    member = SimpleNamespace(
        name="Anna",
        surname="Nowak",
        username="anowak",
        reserve=True,
        canceled=True,
        attended=False,
    )
    session = FakeSession(rows=[guest, member])

    rows = ReportRepository(session).listAttendance(3)

    assert rows == [
        AttendanceRow(
            name="Jan",
            surname="Kowalski",
            username=None,
            reserve=False,
            canceled=False,
            attended=True,
        ),
        AttendanceRow(
            name="Anna",
            surname="Nowak",
            username="anowak",
            reserve=True,
            canceled=True,
            attended=False,
        ),
    ]


def test_list_attendance_empty():
    session = FakeSession()

    assert ReportRepository(session).listAttendance(3) == []


def test_list_attendance_query():
    session = FakeSession()
    ReportRepository(session).listAttendance(3)
    compiled = compileSql(session.statement)
    sql = str(compiled)

    assert "LEFT OUTER JOIN users ON users.id = event_attendances.user_id" in sql
    assert "coalesce(event_attendances.name, users.name)" in sql
    assert "coalesce(event_attendances.surname, users.surname)" in sql
    assert "event_attendances.join_timestamp IS NOT NULL AS attended" in sql
    assert "WHERE event_attendances.event_id = " in sql
    assert "ORDER BY event_attendances.id" in sql
    assert 3 in compiled.params.values()
