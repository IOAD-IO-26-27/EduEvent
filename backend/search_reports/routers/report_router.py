from fastapi import APIRouter, Depends, HTTPException, Path, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from search_reports.db import getSession
from search_reports.errors import AccessDeniedError, EventNotFoundError
from search_reports.models import MAX_DB_INT, MAX_TIMESTAMP, MIN_TIMESTAMP
from search_reports.permissions import (
    CurrentUser,
    IPermissions,
    UnauthorizedError,
    getPermissions,
)
from search_reports.repositories.report_repository import ReportRepository
from search_reports.schemas import DateRange, EventReport, SystemReport
from search_reports.services.report_service import ReportService

# bez auto_error, bo wtedy FastAPI przy braku naglowka daje 403, a kontrakt chce 401
bearer = HTTPBearer(auto_error=False)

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
    id: int = Path(ge=1, le=MAX_DB_INT),
    user: CurrentUser = Depends(requireUser),
    service: ReportService = Depends(getReportService),
):
    try:
        return service.getEventReport(id, user)
    except EventNotFoundError:
        raise HTTPException(404, "Event doesn't exist.")
    except AccessDeniedError:
        raise HTTPException(401, "User doesn't have permission to view this report.")


@router.get(
    "/admin/reports",
    response_model=SystemReport,
    response_model_exclude_none=True,
    tags=["admin"],
)
def getSystemReport(
    startDate: float | None = Query(None, ge=MIN_TIMESTAMP, le=MAX_TIMESTAMP),
    endDate: float | None = Query(None, ge=MIN_TIMESTAMP, le=MAX_TIMESTAMP),
    user: CurrentUser = Depends(requireUser),
    service: ReportService = Depends(getReportService),
):
    # odwrocony okres to zly parametr (422), a nie pusty raport
    if startDate is not None and endDate is not None and startDate > endDate:
        raise HTTPException(422, "startDate must not be later than endDate")

    range = DateRange(startDate=startDate, endDate=endDate)
    try:
        return service.getSystemReport(range, user)
    except AccessDeniedError:
        raise HTTPException(401, "User doesn't have permission to view system reports.")
