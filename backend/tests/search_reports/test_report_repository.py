from datetime import datetime
from types import SimpleNamespace

from sqlalchemy.dialects import postgresql

from search_reports.repositories.report_repository import ReportRepository
from search_reports.schemas import AttendanceRow, DateRange, EventReport, SystemReport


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


def systemRow():
    return SimpleNamespace(
        totalUsers=40,
        activeUsers=25,
        totalEvents=8,
        publishedEvents=6,
        totalRegistrations=120,
        totalAttendances=90,
    )


def runSystemStatistics(dateRange):
    session = FakeSession(rows=[systemRow()])
    report = ReportRepository(session).getSystemStatistics(dateRange)
    return report, compileSql(session.statement)


# 2026-01-01 i 2026-02-01 (UTC)
JANUARY = DateRange(startDate=1767225600, endDate=1769904000)


def test_system_statistics_mapped_to_report():
    report, _ = runSystemStatistics(DateRange())

    assert report == SystemReport(
        totalUsers=40,
        activeUsers=25,
        totalEvents=8,
        publishedEvents=6,
        totalRegistrations=120,
        totalAttendances=90,
    )


def test_system_statistics_counted_by_database_in_one_query():
    _, compiled = runSystemStatistics(JANUARY)
    sql = str(compiled)

    assert sql.count("(SELECT count(") == 6
    assert "users.create_timestamp <= " in sql
    assert "count(DISTINCT login_history.user_id)" in sql
    assert "login_history.success IS true" in sql
    assert 'events.draft IS false) AS "publishedEvents"' in sql
    assert "event_attendances.canceled IS false" in sql
    assert "event_attendances.join_timestamp IS NOT NULL" in sql


def test_system_statistics_without_dates_has_no_period():
    _, compiled = runSystemStatistics(DateRange())
    sql = str(compiled)

    assert " >= " not in sql
    assert " <= " not in sql
    assert compiled.params == {}
    # szkice i odwolane tez sie licza
    assert "events.state" not in sql
    assert 'FROM events) AS "totalEvents"' in sql


def test_each_metric_filters_period_by_its_own_column():
    _, compiled = runSystemStatistics(JANUARY)
    sql = str(compiled)
    params = compiled.params

    for column in [
        "login_history.timestamp",
        "events.start_timestamp",
        "event_attendances.register_timestamp",
        "event_attendances.join_timestamp",
    ]:
        assert f"{column} >= " in sql
        assert f"{column} <= " in sql

    assert params["timestamp_1"] == datetime(2026, 1, 1)
    assert params["timestamp_2"] == datetime(2026, 2, 1)
    assert params["start_timestamp_1"] == datetime(2026, 1, 1)
    assert params["register_timestamp_2"] == datetime(2026, 2, 1)
    assert params["join_timestamp_1"] == datetime(2026, 1, 1)


def test_total_users_has_only_upper_bound():
    _, compiled = runSystemStatistics(JANUARY)
    sql = str(compiled)

    assert "users.create_timestamp >= " not in sql
    assert compiled.params["create_timestamp_1"] == datetime(2026, 2, 1)


def test_only_end_date_skips_lower_bound():
    _, compiled = runSystemStatistics(DateRange(endDate=1769904000))
    sql = str(compiled)

    assert " >= " not in sql
    assert "events.start_timestamp <= " in sql
    assert "users.create_timestamp <= " in sql


def test_only_start_date_skips_upper_bound_and_users_filter():
    _, compiled = runSystemStatistics(DateRange(startDate=1767225600))
    sql = str(compiled)

    assert " <= " not in sql
    assert "events.start_timestamp >= " in sql
    assert 'FROM users) AS "totalUsers"' in sql
