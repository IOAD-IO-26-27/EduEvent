from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from search_reports.db import getSession
from search_reports.models import MAX_DB_INT
from search_reports.permissions import IPermissions, UnauthorizedError, getPermissions
from search_reports.repositories.event_search_repository import EventSearchRepository
from search_reports.schemas import EventPage, EventSearchQuery, SortField, SortOrder
from search_reports.services.event_search_service import EventSearchService

# token jest opcjonalny, wiec bez auto_error (brak naglowka = gosc)
bearer = HTTPBearer(auto_error=False)

# 1970-01-01 .. 3000-01-01 w sekundach. Inaczej toDateTime rzuca OverflowError
# i wychodzi 500 zamiast 422. Rok 3000, bo dalej fromtimestamp nie dziala na Windowsie
MIN_TIMESTAMP = 0
MAX_TIMESTAMP = 32503680000

# przy ogromnym page OFFSET wychodzi poza bigint w Postgresie i jest 500 zamiast 422
MAX_PAGE = 1_000_000

router = APIRouter()


def getEventSearchService(
    session: Session = Depends(getSession),
    permissions: IPermissions = Depends(getPermissions),
) -> EventSearchService:
    return EventSearchService(EventSearchRepository(session), permissions)


# domyslne wartosci sa tez w EventSearchQuery (FastAPI 0.111 nie bierze modelu
# jako query), przy zmianie trzeba poprawic oba miejsca. Limity pilnuje router
@router.get(
    "/event",
    response_model=EventPage,
    response_model_exclude_none=True,
    tags=["any", "user", "organizer", "admin"],
)
def searchEvents(
    page: int = Query(1, ge=1, le=MAX_PAGE),
    size: int = Query(20, ge=1, le=100),
    search: str | None = None,
    category: list[str] | None = Query(None),
    startDate: float | None = Query(None, ge=MIN_TIMESTAMP, le=MAX_TIMESTAMP),
    endDate: float | None = Query(None, ge=MIN_TIMESTAMP, le=MAX_TIMESTAMP),
    organizerId: int | None = Query(None, ge=1, le=MAX_DB_INT),
    availableOnly: bool | None = None,
    sortBy: SortField = SortField.startTimestamp,
    sortOrder: SortOrder = SortOrder.asc,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    permissions: IPermissions = Depends(getPermissions),
    service: EventSearchService = Depends(getEventSearchService),
):
    query = EventSearchQuery(
        page=page,
        size=size,
        search=search,
        category=category,
        startDate=startDate,
        endDate=endDate,
        organizerId=organizerId,
        availableOnly=availableOnly,
        sortBy=sortBy,
        sortOrder=sortOrder,
    )

    # gosc bez tokenu widzi liste publiczna, ale zly token to 401,
    # zeby frontend odswiezyl sesje
    user = None
    if credentials is not None:
        try:
            user = permissions.getCurrentUser(credentials.credentials)
        except UnauthorizedError:
            raise HTTPException(401, "Access token is missing or invalid")

    return service.search(query, user)
