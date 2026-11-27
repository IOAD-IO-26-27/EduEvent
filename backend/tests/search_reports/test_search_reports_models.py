from sqlalchemy.orm import Session

from search_reports.db import getSession
from search_reports.models import (
    Event,
    EventAttendance,
    EventCategory,
    LoginHistoryEntry,
    User,
    eventCategoryAssociations,
)


def columnNames(model):
    return {column.name for column in model.__table__.columns}


def test_models_map_right_tables():
    assert Event.__tablename__ == "events"
    assert EventCategory.__tablename__ == "event_categories"
    assert EventAttendance.__tablename__ == "event_attendances"
    assert User.__tablename__ == "users"
    assert LoginHistoryEntry.__tablename__ == "login_history"
    assert eventCategoryAssociations.name == "event_category_associations"


def test_event_columns():
    assert columnNames(Event) == {
        "id",
        "creator_id",
        "title",
        "description",
        "start_timestamp",
        "end_timestamp",
        "location_name",
        "location",
        "seating",
        "state",
        "allow_unregistered",
        "draft",
    }


def test_event_has_no_attendance_code():
    assert "attendance_code" not in columnNames(Event)
    assert not hasattr(Event, "attendanceCode")


def test_attendance_columns():
    assert columnNames(EventAttendance) == {
        "id",
        "event_id",
        "user_id",
        "name",
        "surname",
        "register_timestamp",
        "reserve",
        "canceled",
        "join_timestamp",
    }


def test_nullable_columns_from_db_sql():
    columns = EventAttendance.__table__.columns
    assert columns["join_timestamp"].nullable
    assert columns["register_timestamp"].nullable
    assert columns["user_id"].nullable


def test_attributes_are_camel_case():
    assert Event.creatorId.property.columns[0].name == "creator_id"
    assert EventAttendance.joinTimestamp.property.columns[0].name == "join_timestamp"
    assert LoginHistoryEntry.userId.property.columns[0].name == "user_id"


def test_category_association():
    names = {column.name for column in eventCategoryAssociations.columns}
    assert names == {"event_id", "category_id"}
    assert Event.categories.property.viewonly


def test_get_session_gives_session():
    sessions = getSession()
    session = next(sessions)

    assert isinstance(session, Session)
    sessions.close()
