import pytest
from pydantic import ValidationError

from search_reports.schemas import EventSchema, EventSearchQuery, SortField, SortOrder


def test_query_defaults():
    query = EventSearchQuery()

    assert query.page == 1
    assert query.size == 20
    assert query.sortBy == SortField.startTimestamp
    assert query.sortOrder == SortOrder.asc
    assert query.search is None
    assert query.category is None


@pytest.mark.parametrize("size", [0, 101])
def test_query_size_out_of_range(size):
    with pytest.raises(ValidationError):
        EventSearchQuery(size=size)


def test_query_page_zero():
    with pytest.raises(ValidationError):
        EventSearchQuery(page=0)


def test_query_wrong_sort_field():
    with pytest.raises(ValidationError):
        EventSearchQuery(sortBy="description")


def test_query_accepts_fractional_dates():
    query = EventSearchQuery(startDate=1765000000.5)

    assert query.startDate == 1765000000.5


def test_event_schema_has_no_attendance_code():
    assert "attendanceCode" not in EventSchema.model_fields

    event = EventSchema(title="Warsztaty", organizerUserId=1, attendanceCode="X1Y2")
    assert "attendanceCode" not in event.model_dump()
