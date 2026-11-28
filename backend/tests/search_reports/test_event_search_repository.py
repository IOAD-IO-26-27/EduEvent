from datetime import datetime

from sqlalchemy.dialects import postgresql

from search_reports.repositories.event_search_repository import EventSearchRepository
from search_reports.schemas import EventSearchQuery, SortField, SortOrder


class FakeSession:
    # zapamietuje zapytanie zamiast wysylac je do bazy

    def __init__(self):
        self.statement = None

    def scalar(self, statement):
        self.statement = statement
        return 7

    def scalars(self, statement):
        self.statement = statement
        return []


def compileSql(statement):
    return statement.compile(dialect=postgresql.dialect())


def runCount(query, includeDrafts=False):
    session = FakeSession()
    total = EventSearchRepository(session).count(query, includeDrafts)
    return total, compileSql(session.statement)


def runFindPage(query, includeDrafts=False):
    session = FakeSession()
    events = EventSearchRepository(session).findPage(query, includeDrafts)
    return events, compileSql(session.statement)


def whereOf(compiled):
    return str(compiled).split("WHERE", 1)[1]


def test_count_returns_number_from_database():
    total, compiled = runCount(EventSearchQuery())

    assert total == 7
    assert "count(*)" in str(compiled)


def test_hides_canceled_and_drafts_by_default():
    _, compiled = runCount(EventSearchQuery())
    sql = str(compiled)

    assert "events.state != %(state_1)s" in sql
    assert compiled.params["state_1"] == "canceled"
    assert "events.draft IS false" in sql


def test_include_drafts_skips_draft_condition():
    _, compiled = runCount(EventSearchQuery(), includeDrafts=True)

    assert "draft" not in whereOf(compiled)


def test_search_is_full_text_on_title_and_description():
    _, compiled = runCount(EventSearchQuery(search="python warsztaty"))
    sql = str(compiled)

    assert "to_tsvector" in sql
    assert "plainto_tsquery" in sql
    assert "coalesce(events.description" in sql
    assert "@@" in sql
    assert "python warsztaty" in compiled.params.values()


def test_filters_by_category_organizer_and_dates():
    query = EventSearchQuery(
        category=["IT", "Sport"],
        organizerId=5,
        startDate=1767225600,
        endDate=1769904000,
    )
    _, compiled = runCount(query)
    sql = str(compiled)
    params = compiled.params.values()

    assert "event_categories.name IN" in sql
    assert "events.creator_id =" in sql
    assert "events.start_timestamp >=" in sql
    assert "events.end_timestamp <=" in sql
    assert 5 in params
    # sekundy zamienione na czas UTC bez strefy, jak w bazie
    assert datetime(2026, 1, 1) in params
    assert datetime(2026, 2, 1) in params


def test_available_only_counts_active_registrations():
    _, compiled = runCount(EventSearchQuery(availableOnly=True))
    sql = str(compiled)

    assert "events.seating IS NULL OR events.seating > (SELECT count" in sql
    assert "event_attendances.reserve IS false" in sql
    assert "event_attendances.canceled IS false" in sql


def test_count_and_find_page_use_same_conditions():
    query = EventSearchQuery(
        search="python", category=["IT"], organizerId=3, availableOnly=True
    )
    countSession = FakeSession()
    pageSession = FakeSession()
    EventSearchRepository(countSession).count(query, False)
    EventSearchRepository(pageSession).findPage(query, False)

    countWhere = countSession.statement.whereclause
    pageWhere = pageSession.statement.whereclause
    assert countWhere.compare(pageWhere)


def test_find_page_default_sort_and_paging():
    events, compiled = runFindPage(EventSearchQuery(page=3, size=10))
    sql = str(compiled)

    assert events == []
    assert "ORDER BY events.start_timestamp, events.id" in sql
    assert "LIMIT" in sql
    assert "OFFSET" in sql
    assert 10 in compiled.params.values()
    assert 20 in compiled.params.values()


def test_find_page_sort_by_title_desc():
    query = EventSearchQuery(sortBy=SortField.title, sortOrder=SortOrder.desc)
    _, compiled = runFindPage(query)

    assert "ORDER BY events.title DESC, events.id" in str(compiled)


def test_find_page_computes_state_and_location_in_sql():
    _, compiled = runFindPage(EventSearchQuery())
    sql = str(compiled)

    assert "CASE WHEN (events.start_timestamp >" in sql
    assert "now()" in sql
    assert "UTC" in compiled.params.values()
    assert "ST_Y(geometry(events.location))" in sql
    assert "ST_X(geometry(events.location))" in sql
    assert "attendance_code" not in sql
