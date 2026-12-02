from fastapi import FastAPI
from fastapi.testclient import TestClient

from search_reports.errors import AccessDeniedError, EventNotFoundError
from search_reports.permissions import CurrentUser, UnauthorizedError, getPermissions
from search_reports.routers.report_router import getReportService, router
from search_reports.schemas import DateRange, EventReport, SystemReport


class FakePermissions:
    # "organizer-token" to uzytkownik 5, "admin-token" to uzytkownik 1,
    # kazdy inny token jest zly

    def getCurrentUser(self, token):
        if token == "organizer-token":
            return CurrentUser(id=5)
        if token == "admin-token":
            return CurrentUser(id=1)
        raise UnauthorizedError()


class FakeService:
    # zapamietuje wywolanie, a zamiast raportu moze zglosic podany wyjatek

    def __init__(self, error=None, unregisteredGuests=3):
        self.error = error
        self.unregisteredGuests = unregisteredGuests
        self.eventId = None
        self.user = None
        self.range = None

    def getEventReport(self, eventId, user):
        self.eventId = eventId
        self.user = user
        if self.error is not None:
            raise self.error
        return EventReport(
            eventId=eventId,
            totalRegistered=10,
            totalReserve=2,
            totalCanceled=1,
            totalAttended=7,
            unregisteredGuestsAttended=self.unregisteredGuests,
        )

    def getSystemReport(self, range, user):
        self.range = range
        self.user = user
        if self.error is not None:
            raise self.error
        return SystemReport(
            totalUsers=40,
            activeUsers=25,
            totalEvents=8,
            publishedEvents=6,
            totalRegistrations=120,
            totalAttendances=90,
        )


def makeClient(service):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[getPermissions] = lambda: FakePermissions()
    app.dependency_overrides[getReportService] = lambda: service
    return TestClient(app)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_organizer_gets_report_in_contract_shape():
    service = FakeService()
    response = makeClient(service).get(
        "/event/12/report", headers=bearer("organizer-token")
    )

    assert response.status_code == 200
    assert response.json() == {
        "eventId": 12,
        "totalRegistered": 10,
        "totalReserve": 2,
        "totalCanceled": 1,
        "totalAttended": 7,
        "unregisteredGuestsAttended": 3,
    }
    assert service.eventId == 12
    assert service.user.id == 5


def test_user_from_token_is_passed_to_service():
    service = FakeService()
    response = makeClient(service).get(
        "/event/12/report", headers=bearer("admin-token")
    )

    assert response.status_code == 200
    assert service.user.id == 1


def test_missing_guest_count_is_left_out_of_json():
    service = FakeService(unregisteredGuests=None)
    response = makeClient(service).get(
        "/event/12/report", headers=bearer("organizer-token")
    )

    assert response.status_code == 200
    assert "unregisteredGuestsAttended" not in response.json()


def test_missing_token_gives_401():
    service = FakeService()
    response = makeClient(service).get("/event/12/report")

    assert response.status_code == 401
    assert response.json()["detail"] == "Access token is missing or invalid"
    assert service.eventId is None


def test_invalid_token_gives_401():
    service = FakeService()
    response = makeClient(service).get("/event/12/report", headers=bearer("expired"))

    assert response.status_code == 401
    assert response.json()["detail"] == "Access token is missing or invalid"
    assert service.eventId is None


def test_access_denied_gives_401():
    service = FakeService(AccessDeniedError())
    response = makeClient(service).get(
        "/event/12/report", headers=bearer("organizer-token")
    )

    assert response.status_code == 401
    assert (
        response.json()["detail"] == "User doesn't have permission to view this report."
    )


def test_missing_event_gives_404():
    service = FakeService(EventNotFoundError())
    response = makeClient(service).get(
        "/event/999/report", headers=bearer("admin-token")
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event doesn't exist."


def test_non_numeric_id_gives_422():
    service = FakeService()
    response = makeClient(service).get(
        "/event/abc/report", headers=bearer("organizer-token")
    )

    assert response.status_code == 422
    assert service.eventId is None


def test_id_out_of_range_gives_422():
    # id z SERIAL sa dodatnie, a liczba spoza INT wywalilaby zapytanie
    for eventId in ["3000000000", "0", "-3000000000"]:
        service = FakeService()
        response = makeClient(service).get(
            f"/event/{eventId}/report", headers=bearer("organizer-token")
        )

        assert response.status_code == 422, eventId
        assert service.eventId is None


# GET /admin/reports


def test_admin_gets_system_report_in_contract_shape():
    service = FakeService()
    response = makeClient(service).get(
        "/admin/reports?startDate=1767225600&endDate=1769904000.5",
        headers=bearer("admin-token"),
    )

    assert response.status_code == 200
    assert response.json() == {
        "totalUsers": 40,
        "activeUsers": 25,
        "totalEvents": 8,
        "publishedEvents": 6,
        "totalRegistrations": 120,
        "totalAttendances": 90,
    }
    assert service.range == DateRange(startDate=1767225600, endDate=1769904000.5)
    assert service.user.id == 1


def test_system_report_without_dates_covers_whole_period():
    service = FakeService()
    response = makeClient(service).get("/admin/reports", headers=bearer("admin-token"))

    assert response.status_code == 200
    assert service.range == DateRange()


def test_system_report_with_equal_dates_is_allowed():
    service = FakeService()
    response = makeClient(service).get(
        "/admin/reports?startDate=1767225600&endDate=1767225600",
        headers=bearer("admin-token"),
    )

    assert response.status_code == 200


def test_system_report_without_token_gives_401():
    service = FakeService()
    response = makeClient(service).get("/admin/reports")

    assert response.status_code == 401
    assert response.json()["detail"] == "Access token is missing or invalid"
    assert service.range is None


def test_system_report_with_invalid_token_gives_401():
    service = FakeService()
    response = makeClient(service).get("/admin/reports", headers=bearer("expired"))

    assert response.status_code == 401
    assert service.range is None


def test_system_report_for_non_admin_gives_401():
    service = FakeService(AccessDeniedError())
    response = makeClient(service).get(
        "/admin/reports", headers=bearer("organizer-token")
    )

    assert response.status_code == 401
    assert (
        response.json()["detail"]
        == "User doesn't have permission to view system reports."
    )


def test_start_date_after_end_date_gives_422():
    service = FakeService()
    response = makeClient(service).get(
        "/admin/reports?startDate=1769904000&endDate=1767225600",
        headers=bearer("admin-token"),
    )

    assert response.status_code == 422
    assert service.range is None


def test_invalid_dates_give_422():
    for url in [
        "/admin/reports?startDate=abc",
        "/admin/reports?startDate=-1",
        "/admin/reports?endDate=1e300",
        "/admin/reports?startDate=nan",
        "/admin/reports?endDate=inf",
    ]:
        service = FakeService()
        response = makeClient(service).get(url, headers=bearer("admin-token"))

        assert response.status_code == 422, url
        assert service.range is None
