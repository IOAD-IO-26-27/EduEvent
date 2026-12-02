from fastapi import FastAPI
from fastapi.testclient import TestClient

from search_reports.permissions import CurrentUser, UnauthorizedError, getPermissions
from search_reports.routers.event_search_router import getEventSearchService, router
from search_reports.schemas import EventPage, EventSchema, PaginationSchema


class FakePermissions:
    # "good-token" nalezy do uzytkownika 7, kazdy inny token jest zly

    def getCurrentUser(self, token):
        if token != "good-token":
            raise UnauthorizedError()
        return CurrentUser(id=7)

    def hasPermission(self, user, permission):
        return False


class FakeService:
    # zapamietuje ostatnie wywolanie i zwraca jedno wydarzenie

    def __init__(self):
        self.query = None
        self.user = None

    def search(self, query, user):
        self.query = query
        self.user = user
        event = EventSchema(id=1, title="Warsztaty", organizerUserId=5)
        pagination = PaginationSchema(
            page=query.page,
            size=query.size,
            totalItems=1,
            totalPages=1,
            hasNext=False,
            hasPrevious=False,
        )
        return EventPage(data=[event], pagination=pagination)


def makeClient(service):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[getPermissions] = lambda: FakePermissions()
    app.dependency_overrides[getEventSearchService] = lambda: service
    return TestClient(app)


def test_returns_page_in_contract_shape():
    service = FakeService()
    response = makeClient(service).get("/event")

    assert response.status_code == 200
    body = response.json()
    assert body["data"] == [
        {"id": 1, "title": "Warsztaty", "category": [], "organizerUserId": 5}
    ]
    assert body["pagination"] == {
        "page": 1,
        "size": 20,
        "totalItems": 1,
        "totalPages": 1,
        "hasNext": False,
        "hasPrevious": False,
    }


def test_request_without_token_is_anonymous():
    service = FakeService()
    response = makeClient(service).get("/event")

    assert response.status_code == 200
    assert service.user is None


def test_valid_token_passes_user_to_service():
    service = FakeService()
    response = makeClient(service).get(
        "/event", headers={"Authorization": "Bearer good-token"}
    )

    assert response.status_code == 200
    assert service.user.id == 7


def test_invalid_token_gives_401():
    service = FakeService()
    response = makeClient(service).get(
        "/event", headers={"Authorization": "Bearer expired"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Access token is missing or invalid"
    assert service.query is None


def test_query_parameters_reach_service():
    service = FakeService()
    response = makeClient(service).get(
        "/event?page=2&size=100&search=python&category=IT&category=Sport"
        "&startDate=1764547200&endDate=1767225599.5&organizerId=5"
        "&availableOnly=true&sortBy=title&sortOrder=desc"
    )

    assert response.status_code == 200
    query = service.query
    assert query.page == 2
    assert query.size == 100
    assert query.search == "python"
    assert query.category == ["IT", "Sport"]
    assert query.startDate == 1764547200
    assert query.endDate == 1767225599.5
    assert query.organizerId == 5
    assert query.availableOnly is True
    assert query.sortBy == "title"
    assert query.sortOrder == "desc"


def test_invalid_parameters_give_422():
    badUrls = [
        "/event?page=0",
        "/event?page=1000001",
        "/event?size=101",
        "/event?sortBy=price",
        "/event?sortOrder=up",
        "/event?startDate=1e300",
        "/event?startDate=nan",
        "/event?endDate=inf",
        "/event?endDate=-1",
        "/event?organizerId=abc",
        "/event?organizerId=3000000000",
        "/event?organizerId=0",
        "/event?organizerId=-3000000000",
    ]
    for url in badUrls:
        service = FakeService()
        response = makeClient(service).get(url)

        assert response.status_code == 422, url
        assert service.query is None
