import pytest

from search_reports.errors import AccessDeniedError, EventNotFoundError
from search_reports.models import Event
from search_reports.permissions import CurrentUser
from search_reports.schemas import DateRange, EventReport, SystemReport
from search_reports.services.report_service import ReportService


class FakeRepository:
    # zwraca ustalone dane i zapamietuje, jak go wolano

    def __init__(self, event=None):
        self.event = event
        self.findEventCalls = []
        self.statisticsCalls = []
        self.systemStatisticsCalls = []

    def findEvent(self, eventId):
        self.findEventCalls.append(eventId)
        return self.event

    def getEventStatistics(self, eventId):
        self.statisticsCalls.append(eventId)
        return EventReport(
            eventId=eventId,
            totalRegistered=10,
            totalReserve=2,
            totalCanceled=1,
            totalAttended=7,
            unregisteredGuestsAttended=3,
        )

    def getSystemStatistics(self, range):
        self.systemStatisticsCalls.append(range)
        return SystemReport(
            totalUsers=40,
            activeUsers=25,
            totalEvents=8,
            publishedEvents=6,
            totalRegistrations=120,
            totalAttendances=90,
        )


class FakePermissions:

    def __init__(self, adminIds=()):
        self.adminIds = adminIds
        self.checkedUsers = []

    def hasPermission(self, user, permission):
        self.checkedUsers.append(user)
        return permission == "admin" and user.id in self.adminIds


def makeEvent(eventId=1, creatorId=5):
    return Event(id=eventId, title="Warsztaty", creatorId=creatorId, draft=False)


def makeService(repository=None, permissions=None):
    return ReportService(
        repository or FakeRepository(), permissions or FakePermissions()
    )


# dostep do raportu


def test_organizer_sees_report_without_asking_permissions():
    repository = FakeRepository(event=makeEvent(eventId=3, creatorId=5))
    permissions = FakePermissions()
    service = makeService(repository, permissions)

    report = service.getEventReport(3, CurrentUser(id=5))

    assert report.eventId == 3
    assert report.totalRegistered == 10
    assert repository.findEventCalls == [3]
    assert repository.statisticsCalls == [3]
    assert permissions.checkedUsers == []


def test_admin_sees_report_of_other_organizer():
    repository = FakeRepository(event=makeEvent(eventId=3, creatorId=5))
    permissions = FakePermissions(adminIds=[1])
    service = makeService(repository, permissions)
    admin = CurrentUser(id=1)

    report = service.getEventReport(3, admin)

    assert report.eventId == 3
    assert repository.statisticsCalls == [3]
    # M3 przyjmuje caly obiekt uzytkownika, nie samo id
    assert permissions.checkedUsers == [admin]


def test_other_user_is_denied_and_statistics_are_not_read():
    repository = FakeRepository(event=makeEvent(creatorId=5))
    service = makeService(repository)

    with pytest.raises(AccessDeniedError):
        service.getEventReport(1, CurrentUser(id=7))

    assert repository.statisticsCalls == []


def test_missing_event_raises_not_found_before_access_check():
    repository = FakeRepository(event=None)
    permissions = FakePermissions()
    service = makeService(repository, permissions)

    with pytest.raises(EventNotFoundError):
        service.getEventReport(99, CurrentUser(id=7))

    assert repository.findEventCalls == [99]
    assert repository.statisticsCalls == []
    assert permissions.checkedUsers == []


# canViewEventReport wprost


def test_can_view_event_report():
    permissions = FakePermissions(adminIds=[1])
    service = makeService(permissions=permissions)
    event = makeEvent(creatorId=5)

    assert service.canViewEventReport(event, CurrentUser(id=5)) is True
    assert service.canViewEventReport(event, CurrentUser(id=1)) is True
    assert service.canViewEventReport(event, CurrentUser(id=7)) is False


# raport systemowy


def test_admin_gets_system_report_for_given_period():
    repository = FakeRepository()
    permissions = FakePermissions(adminIds=[1])
    service = makeService(repository, permissions)
    admin = CurrentUser(id=1)
    period = DateRange(startDate=1767225600, endDate=1769904000)

    report = service.getSystemReport(period, admin)

    assert report.totalUsers == 40
    assert repository.systemStatisticsCalls == [period]
    assert permissions.checkedUsers == [admin]


def test_admin_gets_system_report_without_dates():
    repository = FakeRepository()
    service = makeService(repository, FakePermissions(adminIds=[1]))

    service.getSystemReport(DateRange(), CurrentUser(id=1))

    assert repository.systemStatisticsCalls == [DateRange()]


def test_non_admin_is_denied_system_report():
    repository = FakeRepository()
    service = makeService(repository, FakePermissions(adminIds=[1]))

    with pytest.raises(AccessDeniedError):
        service.getSystemReport(DateRange(), CurrentUser(id=5))

    assert repository.systemStatisticsCalls == []
