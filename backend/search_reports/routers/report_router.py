from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from search_reports.db import getSession
from search_reports.errors import AccessDeniedError, EventNotFoundError
from search_reports.permissions import (
    CurrentUser,
    IPermissions,
    UnauthorizedError,
    getPermissions,
)
from search_reports.repositories.report_repository import ReportRepository
from search_reports.schemas import EventReport
from search_reports.services.report_service import ReportService

# bez auto_error, bo wtedy FastAPI przy braku naglowka daje 403, a kontrakt chce 401
bearer = HTTPBearer(auto_error=False)

# events.id to INT w Postgresie, wieksze id wywala zapytanie (500 zamiast 422)
MAX_EVENT_ID = 2_147_483_647

router = APIRouter()


def getReportService(
    session: Session = Depends(getSession),
    permissions: IPermissions = Depends(getPermissions),
) -> ReportService:
    return ReportService(ReportRepository(session), permissions)


# raporty wymagaja zalogowania, wiec brak tokenu i zly token to ten sam 401 co w M3
# TODO(architekci): po scaleniu zamiast requireUser mozna uzyc requireLogin z accounts
def requireUser(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    permissions: IPermissions = Depends(getPermissions),
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(401, "Access token is missing or invalid")
    try:
        return permissions.getCurrentUser(credentials.credentials)
    except UnauthorizedError:
        raise HTTPException(401, "Access token is missing or invalid")


# id w kontrakcie jest stringiem, ale w bazie to liczba - FastAPI zamienia
# je na int i przy tekscie sam zwraca 422
@router.get(
    "/event/{id}/report",
    response_model=EventReport,
    response_model_exclude_none=True,
    tags=["organizer", "admin"],
)
def getEventReport(
    id: int = Path(le=MAX_EVENT_ID),
    user: CurrentUser = Depends(requireUser),
    service: ReportService = Depends(getReportService),
):
    try:
        return service.getEventReport(id, user)
    except EventNotFoundError:
        raise HTTPException(404, "Event doesn't exist.")
    except AccessDeniedError:
        raise HTTPException(401, "User doesn't have permission to view this report.")
