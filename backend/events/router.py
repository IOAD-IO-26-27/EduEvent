from fastapi import (
    APIRouter,
    Depends,
    Body,
    HTTPException,
    status,
    Response,
    BackgroundTasks,
)
from fastapi.responses import JSONResponse
from .dependencies import (
    getCategoryService,
    getEventService,
    requirePermissions,
    getOptionalUserId,
    getCalendarIntegrationService,
)
from .interfaces import ICategoryService, IEventService
from .schemas import (
    EventDTO,
    EventPublicDTO,
    EventPatchDTO,
    AttendanceMarkItemDTO,
    AttendanceListItemDTO,
    UserAttendanceStatusDTO,
    AttendanceByCodeDTO,
)
from .services import (
    EventNotFoundError,
    EventPublishRequirementsError,
    EventPermissionError,
    EventIllegalOperationError,
    AttendanceNotFoundError,
    eventToCalendarData,
)

# TODO: (ARCHITEKT) Korzystanie z innych modułów
from otherModules.stub_calendar import CalendarIntegrationService, EventData

router = APIRouter(prefix="/event", tags=["events"])


@router.get("/categories", response_model=list[str])
def getCategoriesEndpoint(
    categoryService: ICategoryService = Depends(getCategoryService),
) -> list[str]:
    """Zwraca listę nazw wszystkich dostępnych kategorii wydarzeń."""
    return categoryService.getAllCategories()


@router.delete("/categories", response_model=list[str])
def deleteCategoriesEndpoint(
    categories: list[str] = Body(...),
    categoryService: ICategoryService = Depends(getCategoryService),
    userId: int = Depends(requirePermissions("admin")),
) -> list[str]:
    """Usuwa wskazane kategorie wydarzeń (wymaga uprawnień administratora)."""
    return categoryService.deleteCategories(categories)


@router.put("/categories", response_model=list[str])
def addCategoriesEndpoint(
    categories: list[str] = Body(...),
    categoryService: ICategoryService = Depends(getCategoryService),
    userId: int = Depends(requirePermissions("admin")),
) -> list[str]:
    """Dodaje nowe kategorie wydarzeń i zwraca `409 Conflict` przy duplikatach (wymaga uprawnień administratora)."""
    try:
        return categoryService.addCategories(categories)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.post("", response_model=EventDTO, status_code=status.HTTP_201_CREATED)
def createEventDraftEndpoint(
    payload: EventDTO,
    eventService: IEventService = Depends(getEventService),
    userId: int = Depends(requirePermissions("organizator", "admin")),
) -> EventDTO:
    """Tworzy nowy szkic wydarzenia dla organizatora lub administratora."""
    try:
        return eventService.createEventDraft(payload, userId)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


@router.get(
    "/{eventId}",
    response_model=EventDTO | EventPublicDTO,
    status_code=status.HTTP_200_OK,
)
def getEventEndpoint(
    eventId: int,
    eventService: IEventService = Depends(getEventService),
    userId: int | None = Depends(getOptionalUserId),
) -> EventDTO | EventPublicDTO:
    """Zwraca szczegóły wydarzenia o podanym identyfikatorze."""
    try:
        dto = eventService.getEvent(eventId, userId)
        if dto.attendance_code is None:
            return EventPublicDTO(**dto.model_dump(exclude={"attendance_code"}))
        return dto
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except EventPermissionError as exc:
        status_err = (
            status.HTTP_401_UNAUTHORIZED
            if userId is None
            else status.HTTP_403_FORBIDDEN
        )
        raise HTTPException(status_code=status_err, detail=str(exc)) from exc


@router.patch("/{eventId}", status_code=status.HTTP_200_OK)
def updateEventEndpoint(
    eventId: int,
    payload: EventPatchDTO,
    backgroundTasks: BackgroundTasks,
    eventService: IEventService = Depends(getEventService),
    calendarService: CalendarIntegrationService = Depends(
        getCalendarIntegrationService
    ),
    userId: int = Depends(requirePermissions("admin", "organizator")),
) -> Response:
    """Częściowo modyfikuje dane istniejącego wydarzenia (wymaga uprawnień administratora lub organizatora)."""
    try:
        updatedEvent = eventService.updateEvent(eventId, payload, userId)
        backgroundTasks.add_task(
            calendarService.syncEvent, userId, eventToCalendarData(updatedEvent)
        )
        return Response(status_code=status.HTTP_200_OK)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


@router.post("/{eventId}", status_code=status.HTTP_201_CREATED)
def publishEventEndpoint(
    eventId: int,
    backgroundTasks: BackgroundTasks,
    eventService: IEventService = Depends(getEventService),
    calendarService: CalendarIntegrationService = Depends(
        getCalendarIntegrationService
    ),
    userId: int = Depends(requirePermissions("admin", "organizator")),
) -> Response:
    """Publikuje szkic wydarzenia. Zwraca `403` z listą brakujących pól, gdy wydarzenie nie jest kompletne."""
    try:
        publishedEvent = eventService.publishEvent(eventId, userId)
        backgroundTasks.add_task(
            calendarService.syncEvent, userId, eventToCalendarData(publishedEvent)
        )
        return Response(status_code=status.HTTP_201_CREATED)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventPublishRequirementsError as exc:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content=exc.missingFields,
        )
    except EventPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except EventIllegalOperationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.delete("/{eventId}", status_code=status.HTTP_200_OK)
def deleteEventEndpoint(
    eventId: int,
    backgroundTasks: BackgroundTasks,
    eventService: IEventService = Depends(getEventService),
    calendarService: CalendarIntegrationService = Depends(
        getCalendarIntegrationService
    ),
    userId: int = Depends(requirePermissions("admin", "organizator")),
) -> Response:
    """Usuwa wydarzenie lub oznacza je jako anulowane, jeśli jest opublikowane i ma zapisane na nie osoby."""
    try:
        affectedEvent = eventService.deleteEvent(eventId, userId)
        backgroundTasks.add_task(calendarService.removeEvent, userId, eventId)
        return Response(status_code=status.HTTP_200_OK)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


@router.patch("/{eventId}/attendance", status_code=status.HTTP_200_OK)
def patchEventAttendanceListEndpoint(
    eventId: int,
    payload: list[AttendanceMarkItemDTO] = Body(...),
    eventService: IEventService = Depends(getEventService),
    userId: int = Depends(requirePermissions("organizator", "admin")),
) -> Response:
    """Aktualizuje statusy obecności zapisanych uczestników wydarzenia. Służy do manualnego oznaczania obecności."""
    try:
        eventService.updateAttendance(eventId, userId, payload)
        return Response(status_code=status.HTTP_200_OK)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc
    except AttendanceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.get(
    "/{eventId}/attendance",
    response_model=list[AttendanceListItemDTO],
    status_code=status.HTTP_200_OK,
)
def getEventAttendanceListEndpoint(
    eventId: int,
    eventService: IEventService = Depends(getEventService),
    userId: int = Depends(requirePermissions("organizator", "admin")),
) -> list[AttendanceListItemDTO]:
    """Zwraca listę zapisów i obecności dla wskazanego wydarzenia."""
    try:
        return eventService.getAttendanceList(eventId, userId)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@router.post("/{eventId}/attendance/user", status_code=status.HTTP_201_CREATED)
def registerUserAttendanceEndpoint(
    eventId: int,
    eventService: IEventService = Depends(getEventService),
    userId: int = Depends(requirePermissions("user", "organizator", "admin")),
) -> Response:
    """Zapisuje bieżącego użytkownika na wydarzenie (`201` lista główna, `202` lista rezerwowa)."""
    try:
        is_reserve = eventService.registerUserAttendance(eventId, userId)
        status_code = (
            status.HTTP_202_ACCEPTED if is_reserve else status.HTTP_201_CREATED
        )
        return Response(status_code=status_code)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventIllegalOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete("/{eventId}/attendance/user", status_code=status.HTTP_200_OK)
def cancelAttendanceEndpoint(
    eventId: int,
    eventService: IEventService = Depends(getEventService),
    userId: int = Depends(requirePermissions("user", "organizator", "admin")),
) -> Response:
    """Anuluje zapis bieżącego użytkownika na wydarzenie."""
    try:
        eventService.cancelUserAttendance(eventId, userId)
        return Response(status_code=status.HTTP_200_OK)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventIllegalOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@router.get(
    "/{eventId}/attendance/user",
    response_model=UserAttendanceStatusDTO,
    status_code=status.HTTP_200_OK,
)
def getAttendanceStatusEndpoint(
    eventId: int,
    eventService: IEventService = Depends(getEventService),
    userId: int = Depends(requirePermissions("user", "organizator", "admin")),
) -> UserAttendanceStatusDTO:
    """Zwraca status zapisu (lista rezerwowa) i obecność bieżącego użytkownika na wydarzeniu."""
    try:
        return eventService.getUserAttendance(eventId, userId)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventPermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.put("/{eventId}/attendance/user", status_code=status.HTTP_200_OK)
def setAttendanceByCodeEndpoint(
    eventId: int,
    payload: AttendanceByCodeDTO,
    eventService: IEventService = Depends(getEventService),
    userId: int | None = Depends(getOptionalUserId),
) -> Response:
    """Potwierdza obecność zalogowanego użytkownika lub gościa na podstawie kodu wydarzenia."""
    try:
        eventService.setAttendanceByCode(eventId, payload, userId=userId)
        return Response(status_code=status.HTTP_200_OK)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (EventIllegalOperationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except EventPermissionError as exc:
        status_err = (
            status.HTTP_401_UNAUTHORIZED
            if userId is None
            else status.HTTP_403_FORBIDDEN
        )
        raise HTTPException(
            status_code=status_err,
            detail=str(exc),
        ) from exc
