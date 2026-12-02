from datetime import datetime, timezone
from .interfaces import ICategoryService, IEventService
from .repositories import CategoryRepository, EventRepository
from .models import Event, EventAttendance
from .schemas import (
    EventDTO,
    LocationDTO,
    EventPatchDTO,
    EventState,
    AttendanceListItemDTO,
    RegisteredAttendanceItemDTO,
    UnregisteredAttendanceItemDTO,
    AttendanceUserInfoDTO,
    UserAttendanceStatusDTO,
    AttendanceByCodeDTO,
)

import string
import secrets

# TODO: (ARCHITEKT) Korzystanie z innych modułów
from otherModules.stub_permissions import IPermissions
from otherModules.stub_calendar import EventData
from otherModules.stub_notifications import EventData as NotifEventData, INotifTrigger

# I am tired boss.
# VVV Point of no return VVV

def toEpochSeconds(dt: datetime | None) -> int | None:
    """Konwertuje obiekt `datetime` na timestamp w sekundach."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def fromEpochSeconds(ts: int | None) -> datetime | None:
    """Konwertuje timestamp w sekundach na obiekt `datetime` w czasie UTC."""
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)


def locationToDTO(loc) -> LocationDTO | None:
    """Konwertuje lokalizację (obiekt z `lat/lon`), słownik lub napis WKT/EWKT) na `LocationDTO`."""
    if loc is None:
        return None

    if hasattr(loc, "lat") and hasattr(loc, "lon"):
        return LocationDTO(lat=float(loc.lat), lon=float(loc.lon))

    if isinstance(loc, dict):
        return LocationDTO(lat=float(loc["lat"]), lon=float(loc["lon"]))

    if isinstance(loc, str):
        # Obsługa np. "POINT(21.0122 52.2297)" lub "SRID=4326;POINT(21.0122 52.2297)"
        inner = loc.split("(", 1)[1].split(")", 1)[0].strip()
        lonStr, latStr = inner.split()
        return LocationDTO(lat=float(latStr), lon=float(lonStr))

    raise TypeError(f"Unsupported location type: {type(loc).__name__}")


def eventToDto(event: Event, attendanceCode: str | None = None) -> EventDTO:
    """Mapuje encję ORM `Event` na model `EventDTO`."""
    return EventDTO(
        id=event.id,
        title=event.title,
        description=event.description,
        start_timestamp=toEpochSeconds(event.start_timestamp),
        end_timestamp=toEpochSeconds(event.end_timestamp),
        location_name=event.location_name,
        location=locationToDTO(event.location),
        category=[cat.name for cat in event.categories],
        seating=event.seating,
        state=event.state,
        allow_unregistered=event.allow_unregistered,
        draft=event.draft,
        organizer_user_id=event.creator_id,
        attendance_code=attendanceCode,
    )


def eventToCalendarData(event: Event) -> EventData:
    """Mapuje encję `Event` na `EventData` dla `ICalendarSync`."""
    return EventData(
        eventId=event.id,
        title=event.title,
        description=event.description,
        startTimestamp=event.start_timestamp or datetime.min,
        endTimestamp=event.end_timestamp or datetime.min,
        locationName=event.location_name,
    )


def eventToNotifEventData(event: Event) -> NotifEventData:
    """Mapuje encję `Event` na `EventData` dla `INotifTrigger`."""
    return NotifEventData(
        event_id=event.id,
        title=event.title,
        description=event.description,
        start_timestamp=event.start_timestamp,
        end_timestamp=event.end_timestamp,
        location_name=event.location_name,
    )


ATTENDANCE_CODE_ALPHABET = string.ascii_uppercase + string.digits


def generateAttendanceCode(length: int = 8) -> str:
    """Generuje losowy kod obecności złożony z wielkich liter alfabetu łacińskiego i cyfr."""
    return "".join(secrets.choice(ATTENDANCE_CODE_ALPHABET) for _ in range(length))


class EventNotFoundError(Exception):
    """Wyjątek rzucany, gdy wskazane wydarzenie nie istnieje."""

    pass


class EventPermissionError(Exception):
    """Wyjątek rzucany przy braku wymaganych uprawnień do operacji na wydarzeniu lub zapisach."""

    pass


class EventIllegalOperationError(Exception):
    """Wyjątek rzucany, gdy operacja jest niedozwolona ze względu na stan wydarzenia lub zapisu."""

    pass


class AttendanceNotFoundError(Exception):
    """Wyjątek rzucany, gdy wpis obecności/zapisu nie istnieje lub jest nieaktywny."""

    pass


class EventPublishRequirementsError(Exception):
    """Wyjątek rzucany, gdy wydarzenie nie spełnia wymagań publikacji. Przechowuje brakujące pola."""

    def __init__(self, missingFields: list[str]):
        self.missingFields = missingFields
        super().__init__(", ".join(missingFields))


class CategoryService(ICategoryService):
    """Serwis logiki biznesowej dla kategorii wydarzeń."""

    def __init__(self, repo: CategoryRepository):
        """Inicjalizuje serwis repozytorium kategorii."""
        self.repo = repo

    # GET /events/categories
    def getAllCategories(self) -> list[str]:
        return [item.name for item in self.repo.listAll()]

    # PUT /events/categories
    def addCategories(self, categories: list[str]) -> list[str]:
        return self.repo.addByNames(categories)

    # DELETE /events/categories
    def deleteCategories(self, categories: list[str]) -> list[str]:
        return self.repo.deleteByNames(categories)


class EventService(IEventService):
    """Serwis logiki biznesowej obsługujący wydarzenia, publikację oraz zapisy i obecności."""

    def __init__(
        self,
        eventRepo: EventRepository,
        categoryRepo: CategoryRepository,
        permissions: IPermissions | None = None,
        notifTrigger: INotifTrigger | None = None,
    ):
        """Inicjalizuje serwis repozytoriami wydarzeń i kategorii."""
        self.eventRepo = eventRepo
        self.categoryRepo = categoryRepo
        self.permissions = permissions if permissions is not None else IPermissions()
        self.notifTrigger = notifTrigger

    # POST /event
    def createEventDraft(self, eventData: EventDTO, userId: int) -> EventDTO:
        # organizerUserId musi być zalogowanym użytkownikiem (z tokenu).
        # Wyjątek: administrator może utworzyć szkic w imieniu innego organizatora.
        organizerId = eventData.organizer_user_id
        if organizerId != userId and not self.permissions.hasPermission(
            userId, "admin"
        ):
            raise EventPermissionError(
                f"User {userId} cannot create events on behalf of user {organizerId}"
            )

        # Pobieranie czasów w celu sprawdzenia, czy wydarzenie
        # nie jest tworzone w przeszłości
        nowUtc = datetime.now(timezone.utc).replace(tzinfo=None)
        startDate = fromEpochSeconds(eventData.start_timestamp)
        endDate = fromEpochSeconds(eventData.end_timestamp)

        if startDate is not None and startDate < nowUtc:
            raise ValueError("Cannot create an event in the past")

        if startDate is not None and endDate is not None and endDate <= startDate:
            raise ValueError("Event end time must be after start time")

        # Ustawiamy kod obecności na ten otrzymany lub go generujemy
        attendanceCode = eventData.attendance_code or generateAttendanceCode()

        # Tworzenie obiektu klasy Event
        event = Event(
            creator_id=eventData.organizer_user_id,
            title=eventData.title,
            description=eventData.description,
            start_timestamp=fromEpochSeconds(eventData.start_timestamp),
            end_timestamp=fromEpochSeconds(eventData.end_timestamp),
            location_name=eventData.location_name,
            seating=eventData.seating,
            state=(
                eventData.state.value
                if hasattr(eventData.state, "value")
                else str(eventData.state)
            ),
            allow_unregistered=eventData.allow_unregistered,
            draft=True,
            attendance_code=attendanceCode,
        )

        # Jeśli podano `location` to go rzutujemy do klasy Location
        if eventData.location is not None:
            self.eventRepo.setLocationPoint(
                event, lat=eventData.location.lat, lon=eventData.location.lon
            )

        # Jeśli podano `category`
        if eventData.category:
            requestedNames = set(eventData.category)
            categories = self.categoryRepo.listAll()
            foundNames = {cat.name for cat in categories}

            # Sprawdzanie czy wszystkie potrzebne kategorie istnieją w bazie danych
            missingNames = [name for name in requestedNames if name not in foundNames]
            if missingNames:
                raise ValueError(f"Unknown categories: {', '.join(missingNames)}")

            event.categories = [cat for cat in categories if cat.name in requestedNames]

        saved = self.eventRepo.createDraft(event)
        return eventToDto(saved, attendanceCode=attendanceCode)

    def resolveEventState(self, event: Event, nowUtc: datetime) -> str:
        """Wyznacza aktualny stan wydarzenia na podstawie jego statusu, fladze szkicu i czasu UTC."""
        if event.state == EventState.CANCELED.value or event.draft:
            return event.state

        if event.end_timestamp is not None and nowUtc >= event.end_timestamp:
            return EventState.COMPLETE.value

        if event.start_timestamp is not None and nowUtc >= event.start_timestamp:
            return EventState.ACTIVE.value

        return EventState.UPCOMING.value

    # GET /event/{id}
    def getEvent(self, eventId: int, userId: int | None = None) -> EventDTO:
        event = self.eventRepo.getById(eventId)
        if event is None:
            raise EventNotFoundError(f"Event of id={eventId} does not exist")

        isAdmin = userId is not None and self.permissions.hasPermission(userId, "admin")
        canView = userId is not None and (event.creator_id == userId or isAdmin)
        if event.draft and not canView:
            raise EventPermissionError(
                f"Insufficient permissions to view draft event {eventId}"
            )

        # Automatyczne aktualizowanie statusu wydarzenia przy odczycie
        nowUtc = datetime.now(timezone.utc).replace(tzinfo=None)
        computedState = self.resolveEventState(event, nowUtc)
        if event.state != computedState:
            event.state = computedState
            self.eventRepo.update(event)

        attendanceCode = event.attendance_code if canView else None
        return eventToDto(event, attendanceCode)

    def ensureCanManageEvent(self, event: Event, userId: int) -> None:
        """Sprawdza, czy użytkownik jest administratorem lub twórcą wydarzenia. W przeciwnym razie rzuca błąd."""
        if (
            self.permissions.hasPermission(userId, "admin")
            or event.creator_id == userId
        ):
            return
        raise EventPermissionError(
            f"User {userId} does not have permission to manage event {event.id}"
        )

    # PATCH /event/{id}
    def updateEvent(self, eventId: int, patchData: EventPatchDTO, userId: int) -> Event:
        event = self.eventRepo.getById(eventId)
        if event is None:
            raise EventNotFoundError(f"Event of id={eventId} does not exist")

        self.ensureCanManageEvent(event, userId)

        oldStart = event.start_timestamp
        oldEnd = event.end_timestamp
        oldState = event.state

        # Sprawdzanie, jakie informacje zostały przekazane w żądaniu
        if "title" in patchData.model_fields_set:
            if patchData.title is None:
                raise ValueError("Field 'title' cannot be null")
            event.title = patchData.title
        if "description" in patchData.model_fields_set:
            event.description = patchData.description
        if "start_timestamp" in patchData.model_fields_set:
            event.start_timestamp = fromEpochSeconds(patchData.start_timestamp)
        if "end_timestamp" in patchData.model_fields_set:
            event.end_timestamp = fromEpochSeconds(patchData.end_timestamp)
        if "location_name" in patchData.model_fields_set:
            event.location_name = patchData.location_name
        # seating=null w żądaniu oznacza brak limitu miejsc (NULL w bazie), dlatego
        # sprawdzamy, czy pole zostało przysłane, a nie czy ma wartość
        if "seating" in patchData.model_fields_set:
            event.seating = patchData.seating
        if patchData.state is not None:
            event.state = (
                patchData.state.value
                if hasattr(patchData.state, "value")
                else str(patchData.state)
            )
        if patchData.allow_unregistered is not None:
            event.allow_unregistered = patchData.allow_unregistered
        if patchData.subscriber_group is not None:
            event.subscriber_group = patchData.subscriber_group

        if "location" in patchData.model_fields_set:
            if patchData.location is None:
                event.location = None
            else:
                self.eventRepo.setLocationPoint(
                    event,
                    lat=patchData.location.lat,
                    lon=patchData.location.lon,
                )

        if patchData.category is not None:
            requestedNames = set(patchData.category)
            if requestedNames:
                categories = self.categoryRepo.listAll()
                foundNames = {cat.name for cat in categories}
                missingNames = [
                    name for name in requestedNames if name not in foundNames
                ]
                if missingNames:
                    raise ValueError(f"Unknown categories: {', '.join(missingNames)}")
                event.categories = [
                    cat for cat in categories if cat.name in requestedNames
                ]
            else:
                event.categories = []

        if patchData.attendance_code is not None:
            event.attendance_code = patchData.attendance_code

        if "organizer_user_id" in patchData.model_fields_set:
            if patchData.organizer_user_id is None:
                raise ValueError("Field 'organizerUserId' cannot be null")
            if (
                patchData.organizer_user_id != event.creator_id
                and not self.permissions.hasPermission(userId, "admin")
            ):
                raise EventPermissionError("Only admin can change event organizer")
            event.creator_id = patchData.organizer_user_id

        if not event.draft:
            missing = event.validateForPublishing()
            if missing:
                raise ValueError(
                    f"Published event cannot have missing or invalid required fields: {', '.join(missing)}"
                )

        updated = self.eventRepo.update(event)

        scheduleOrStateChanged = (
            updated.start_timestamp != oldStart
            or updated.end_timestamp != oldEnd
            or updated.state != oldState
        )
        if self.notifTrigger is not None and scheduleOrStateChanged:
            recipents = (
                [updated.subscriber_group]
                if updated.subscriber_group is not None
                else None
            )
            self.notifTrigger.handle_event_trigger(
                event_id=updated.id,
                trigger_type="event_updated",
                recipient_user_ids=recipents,
                event_data=eventToNotifEventData(updated),
            )

        return updated

    # POST /event/{id}
    def publishEvent(self, eventId: int, userId: int) -> Event:
        event = self.eventRepo.getById(eventId)
        if event is None:
            raise EventNotFoundError(f"Event of id={eventId} does not exist")

        self.ensureCanManageEvent(event, userId)

        if not event.draft:
            raise EventIllegalOperationError("Event is already published")

        missing = event.validateForPublishing()
        if missing:
            raise EventPublishRequirementsError(missing)

        event.draft = False
        return self.eventRepo.update(event)

    # DELETE /event/{id}
    def deleteEvent(self, eventId: int, userId: int) -> Event:
        event = self.eventRepo.getById(eventId)
        if event is None:
            raise EventNotFoundError(f"Event of id={eventId} does not exist")

        self.ensureCanManageEvent(event, userId)

        if not event.draft and self.eventRepo.hasActiveAttendees(event.id):
            event.state = EventState.CANCELED.value
            return self.eventRepo.update(event)

        self.eventRepo.delete(event)
        return event

    def ensureEventIsUpcomingForRegistration(self, event: Event) -> None:
        """Sprawdza, czy wydarzenie jest opublikowane i nadchodzące przed zapisem uczestnika."""
        nowUtc = datetime.now(timezone.utc).replace(tzinfo=None)

        if event.draft:
            raise EventIllegalOperationError("Cannot register for a draft event")

        if (
            event.state == EventState.CANCELED.value
            or event.state == EventState.COMPLETE.value
        ):
            raise EventIllegalOperationError("Event is not upcoming")

        if event.start_timestamp is None or event.start_timestamp <= nowUtc:
            raise EventIllegalOperationError(
                "Event is not in upcoming state based on schedule"
            )

    def updateAttendance(self, eventID, userId, attendanceUpdates):
        try:
            event = self.eventRepo.getByIdForUpdate(eventID)
            if event is None:
                raise EventNotFoundError(f"Event of id={eventID} does not exist")

            self.ensureCanManageEvent(event, userId)

            nowUtc = datetime.now(timezone.utc).replace(tzinfo=None)
            for item in attendanceUpdates:
                record = self.eventRepo.getUserAttendance(eventID, item.user_id)
                if record is None or record.canceled:
                    raise AttendanceNotFoundError(
                        f"User {item.user_id} is not on the active attendance list for event {eventID}"
                    )

                if item.attendance:
                    if record.join_timestamp is None:
                        record.join_timestamp = nowUtc
                    record.register_method_id = 2
                else:
                    record.join_timestamp = None

            self.eventRepo.commitTransaction()
        except Exception:
            self.eventRepo.rollbackTransaction()
            raise

    def getAttendanceList(
        self, eventId: int, userId: int
    ) -> list[AttendanceListItemDTO]:
        event = self.eventRepo.getById(eventId)
        if event is None:
            raise EventNotFoundError(f"Event of id={eventId} does not exist")

        self.ensureCanManageEvent(event, userId)

        records = self.eventRepo.listAttendancesByEventId(eventId)
        result: list[AttendanceListItemDTO] = []

        for record in records:
            if record.user_id is not None:
                details = self.eventRepo.getUserDetailsById(record.user_id)
                username = details[0] if details and details[0] else None
                name = details[1] if details and details[1] else None
                surname = details[2] if details and details[2] else None

                result.append(
                    RegisteredAttendanceItemDTO(
                        user=AttendanceUserInfoDTO(
                            id=record.user_id,
                            username=username,
                            name=name,
                            surname=surname,
                        ),
                        is_reserve=record.reserve,
                        register_timestamp=toEpochSeconds(record.register_timestamp)
                        or 0,
                        join_timestamp=toEpochSeconds(record.join_timestamp),
                    )
                )
            elif event.allow_unregistered and record.join_timestamp is not None:
                result.append(
                    UnregisteredAttendanceItemDTO(
                        name=record.name,
                        surname=record.surname,
                        join_timestamp=toEpochSeconds(record.join_timestamp) or 0,
                    )
                )

        return result

    def registerUserAttendance(self, eventId: int, userId: int) -> bool:
        try:
            event = self.eventRepo.getByIdForUpdate(eventId)
            if event is None:
                raise EventNotFoundError(f"Event of id={eventId} does not exist")

            if event.draft:
                raise EventIllegalOperationError("Cannot register for a draft event")

            self.ensureEventIsUpcomingForRegistration(event)

            existing = self.eventRepo.getUserAttendance(eventId, userId)
            if existing is not None and not existing.canceled:
                raise EventIllegalOperationError(
                    "User is already registered for this event"
                )

            isReserve = False
            if event.seating is not None:
                mainCount = self.eventRepo.countMainAttendees(eventId)
                if mainCount >= event.seating:
                    isReserve = True

            nowUtc = datetime.now(timezone.utc).replace(tzinfo=None)

            if existing is not None:
                existing.canceled = False
                existing.reserve = isReserve
                existing.register_timestamp = nowUtc
                existing.join_timestamp = None
            else:
                attendance = EventAttendance(
                    event_id=eventId,
                    user_id=userId,
                    register_timestamp=nowUtc,
                    register_method_id=None,
                    reserve=isReserve,
                    canceled=False,
                )
                self.eventRepo.addAttendance(attendance)

            self.eventRepo.commitTransaction()

            if self.notifTrigger is not None:
                self.notifTrigger.handle_event_trigger(
                    event_id=eventId,
                    trigger_type="attendance_registered",
                    recipient_user_ids=[userId],
                    event_data=eventToNotifEventData(event),
                )

            return isReserve
        except Exception:
            self.eventRepo.rollbackTransaction()
            raise

    def cancelUserAttendance(self, eventId: int, userId: int) -> None:
        try:
            event = self.eventRepo.getByIdForUpdate(eventId)
            if event is None:
                raise EventNotFoundError(f"Event of id={eventId} does not exist")

            attendance = self.eventRepo.getUserAttendance(eventId, userId)
            if attendance is None or attendance.canceled:
                raise EventIllegalOperationError(
                    f"User {userId} has no active attendance for event {eventId}"
                )

            wasOnMainList = not attendance.reserve

            attendance.canceled = True
            attendance.reserve = False

            promotedUserId: int | None = None
            if wasOnMainList:
                nextInReserve = self.eventRepo.getFirstReserveAttendance(eventId)
                if nextInReserve is not None:
                    nextInReserve.reserve = False
                    promotedUserId = nextInReserve.user_id

            self.eventRepo.commitTransaction()

            if self.notifTrigger is not None:
                notifData = eventToNotifEventData(event)
                self.notifTrigger.handle_event_trigger(
                    event_id=eventId,
                    trigger_type="attendance_canceled",
                    recipient_user_ids=[userId],
                    event_data=notifData,
                )
                if promotedUserId is not None:
                    self.notifTrigger.handle_event_trigger(
                        event_id=eventId,
                        trigger_type="reserve_promoted",
                        recipient_user_ids=[promotedUserId],
                        event_data=notifData,
                    )
        except Exception:
            self.eventRepo.rollbackTransaction()
            raise

    def getUserAttendance(self, eventId: int, userId: int) -> UserAttendanceStatusDTO:
        event = self.eventRepo.getById(eventId)
        if event is None:
            raise EventNotFoundError(f"Event of id={eventId} does not exist")

        attendance = self.eventRepo.getUserAttendance(eventId, userId)
        if attendance is None or attendance.canceled:
            raise EventPermissionError(
                f"User {userId} is not on the attendance list for event {eventId}"
            )

        return UserAttendanceStatusDTO(
            is_reserve=bool(attendance.reserve),
            attendance_marked=attendance.join_timestamp is not None,
        )

    def setAttendanceByCode(
        self,
        eventId: int,
        payload: AttendanceByCodeDTO,
        userId: int | None = None,
    ) -> None:
        try:
            event = self.eventRepo.getByIdForUpdate(eventId)
            if event is None:
                raise EventNotFoundError(f"Event of id={eventId} does not exist")

            nowUtc = datetime.now(timezone.utc).replace(tzinfo=None)
            isGuest = payload.name is not None and payload.surname is not None

            if event.draft:
                raise EventIllegalOperationError(
                    "Cannot mark attendance for a draft event"
                )

            if event.state == EventState.CANCELED.value:
                raise EventIllegalOperationError(
                    "Cannot mark attendance for a canceled event"
                )

            if (
                not event.attendance_code
                or payload.attendance_code != event.attendance_code
            ):
                raise EventIllegalOperationError("Invalid attendance code")

            if isGuest:
                if not event.allow_unregistered:
                    raise EventPermissionError(
                        "Anonymous attendance is not allowed for this event"
                    )
                attendance = EventAttendance(
                    event_id=eventId,
                    user_id=None,
                    name=payload.name.strip(),
                    surname=payload.surname.strip(),
                    register_timestamp=None,
                    register_method_id=1,
                    reserve=False,
                    canceled=False,
                    join_timestamp=nowUtc,
                )
                self.eventRepo.addAttendance(attendance)
            else:
                if userId is None:
                    raise EventPermissionError(
                        "User must be logged in to set attendance"
                    )

                attendance = self.eventRepo.getUserAttendance(eventId, userId)
                if attendance is None or attendance.canceled:
                    raise EventPermissionError(
                        f"User {userId} is not on the attendance list for event {eventId}"
                    )

                if attendance.join_timestamp is None:
                    attendance.join_timestamp = nowUtc

            self.eventRepo.commitTransaction()
        except Exception:
            self.eventRepo.rollbackTransaction()
            raise
