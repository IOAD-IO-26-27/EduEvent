from datetime import datetime

from search_reports.models import Event, EventCategory
from search_reports.permissions import CurrentUser
from search_reports.schemas import EventSearchQuery, EventState
from search_reports.services.event_search_service import EventSearchService


class FakeRepository:
    # zwraca ustalone dane i zapamietuje, jak go wolano

    def __init__(self, total=0, events=None):
        self.total = total
        self.events = events or []
        self.countCalls = []
        self.findPageCalls = []

    def count(self, query, includeDrafts):
        self.countCalls.append(includeDrafts)
        return self.total

    def findPage(self, query, includeDrafts):
        self.findPageCalls.append(includeDrafts)
        return self.events


class FakePermissions:

    def __init__(self, adminIds=()):
        self.adminIds = adminIds
        self.checkedUsers = []

    def hasPermission(self, user, permission):
        self.checkedUsers.append(user)
        return permission == "admin" and user.id in self.adminIds


def makeEvent(eventId=1, draft=False, currentState="upcoming"):
    return Event(
        id=eventId,
        title="Warsztaty",
        creatorId=5,
        draft=draft,
        allowUnregistered=True,
        currentState=currentState,
        categories=[],
    )


def makeService(repository=None, permissions=None):
    return EventSearchService(
        repository or FakeRepository(), permissions or FakePermissions()
    )


# widocznosc szkicow


def test_anonymous_user_does_not_see_drafts():
    permissions = FakePermissions()
    service = makeService(permissions=permissions)

    assert service.canSeeDrafts(EventSearchQuery(organizerId=5), None) is False
    assert permissions.checkedUsers == []


def test_regular_user_does_not_see_drafts():
    service = makeService()
    user = CurrentUser(id=7)

    assert service.canSeeDrafts(EventSearchQuery(), user) is False
    assert service.canSeeDrafts(EventSearchQuery(organizerId=5), user) is False


def test_organizer_sees_own_drafts_without_asking_permissions():
    permissions = FakePermissions()
    service = makeService(permissions=permissions)

    assert service.canSeeDrafts(EventSearchQuery(organizerId=5), CurrentUser(id=5))
    assert permissions.checkedUsers == []


def test_admin_sees_drafts_of_other_organizer():
    permissions = FakePermissions(adminIds=[1])
    service = makeService(permissions=permissions)
    admin = CurrentUser(id=1, permissions={"admin"})

    assert service.canSeeDrafts(EventSearchQuery(organizerId=5), admin) is True
    # M3 przyjmuje caly obiekt uzytkownika, nie samo id
    assert permissions.checkedUsers == [admin]


def test_admin_without_organizer_filter_does_not_see_drafts():
    permissions = FakePermissions(adminIds=[1])
    repository = FakeRepository()
    service = makeService(repository=repository, permissions=permissions)
    admin = CurrentUser(id=1, permissions={"admin"})

    service.search(EventSearchQuery(), admin)

    assert repository.countCalls == [False]
    assert permissions.checkedUsers == []


def test_search_passes_draft_decision_to_repository():
    repository = FakeRepository(total=1, events=[makeEvent()])
    service = makeService(repository=repository)

    service.search(EventSearchQuery(organizerId=5), CurrentUser(id=5))

    assert repository.countCalls == [True]
    assert repository.findPageCalls == [True]


# wynik i stronicowanie


def test_empty_result_skips_find_page():
    repository = FakeRepository(total=0)
    service = makeService(repository=repository)

    page = service.search(EventSearchQuery(), None)

    assert repository.findPageCalls == []
    assert page.data == []
    assert page.pagination.totalItems == 0
    assert page.pagination.totalPages == 0
    assert page.pagination.hasNext is False


def test_search_returns_mapped_events_and_pagination():
    events = [makeEvent(eventId=1), makeEvent(eventId=2)]
    repository = FakeRepository(total=12, events=events)
    service = makeService(repository=repository)

    page = service.search(EventSearchQuery(page=2, size=2), None)

    assert repository.countCalls == [False]
    assert [event.id for event in page.data] == [1, 2]
    assert page.pagination.page == 2
    assert page.pagination.totalItems == 12
    assert page.pagination.totalPages == 6


def test_pagination_first_page():
    pagination = makeService().buildPagination(1, 10, 25)

    assert pagination.totalPages == 3
    assert pagination.hasNext is True
    assert pagination.hasPrevious is False


def test_pagination_last_page():
    pagination = makeService().buildPagination(3, 10, 25)

    assert pagination.totalPages == 3
    assert pagination.hasNext is False
    assert pagination.hasPrevious is True


def test_pagination_full_last_page():
    pagination = makeService().buildPagination(2, 10, 20)

    assert pagination.totalPages == 2
    assert pagination.hasNext is False


# mapowanie Event -> EventSchema


def test_to_event_schema_maps_all_fields():
    event = Event(
        id=3,
        title="Hackathon",
        description="48 godzin kodowania",
        startTimestamp=datetime(2026, 12, 10, 9, 0),
        endTimestamp=datetime(2026, 12, 12, 9, 0),
        locationName="Budynek A",
        lat=51.75,
        lon=19.45,
        seating=40,
        currentState="active",
        allowUnregistered=False,
        draft=True,
        creatorId=8,
        categories=[EventCategory(name="IT"), EventCategory(name="Nauka")],
    )

    schema = makeService().toEventSchema(event)

    assert schema.id == 3
    assert schema.title == "Hackathon"
    assert schema.description == "48 godzin kodowania"
    # czas z bazy to UTC, kontrakt chce sekund
    assert schema.startTimestamp == 1796893200.0
    assert schema.endTimestamp == 1797066000.0
    assert schema.locationName == "Budynek A"
    assert schema.location.lat == 51.75
    assert schema.location.lon == 19.45
    assert schema.seating == 40
    assert schema.state == EventState.active
    assert schema.allowUnregistered is False
    assert schema.draft is True
    assert schema.organizerUserId == 8
    assert schema.category == ["IT", "Nauka"]


def test_to_event_schema_draft_without_dates_and_location():
    event = makeEvent(draft=True, currentState="upcoming")

    schema = makeService().toEventSchema(event)

    assert schema.startTimestamp is None
    assert schema.endTimestamp is None
    assert schema.location is None


def test_to_event_schema_has_no_attendance_code():
    schema = makeService().toEventSchema(makeEvent())

    assert "attendanceCode" not in schema.model_dump()
