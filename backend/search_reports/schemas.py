from enum import Enum

from pydantic import BaseModel, Field


class SortField(str, Enum):
    startTimestamp = "startTimestamp"
    title = "title"
    seating = "seating"


class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"


class ExportFormat(str, Enum):
    csv = "csv"
    pdf = "pdf"


class EventState(str, Enum):
    upcoming = "upcoming"
    active = "active"
    complete = "complete"
    canceled = "canceled"


# Parametry zapytan
class EventSearchQuery(BaseModel):
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=100)
    search: str | None = None
    category: list[str] | None = None
    # sekundy (unix), klient moze wyslac ulamek
    startDate: float | None = None
    endDate: float | None = None
    organizerId: int | None = None
    availableOnly: bool | None = None
    # kontrakt nie podaje domyslnego sortowania, przyjelismy date rozpoczecia
    sortBy: SortField = SortField.startTimestamp
    sortOrder: SortOrder = SortOrder.asc


class DateRange(BaseModel):
    startDate: float | None = None
    endDate: float | None = None


# Odpowiedzi
class Location(BaseModel):
    lat: float
    lon: float


class EventSchema(BaseModel):
    # bez attendanceCode, kod obecnosci nie moze wyjsc z modulu (odstepstwo od diagramu)
    id: int | None = None
    title: str
    description: str | None = None
    startTimestamp: float | None = None
    endTimestamp: float | None = None
    locationName: str | None = None
    location: Location | None = None
    category: list[str] = []
    seating: int | None = None
    state: EventState | None = None
    allowUnregistered: bool | None = None
    draft: bool | None = None
    organizerUserId: int


class PaginationSchema(BaseModel):
    page: int
    size: int
    totalItems: int
    totalPages: int
    hasNext: bool
    hasPrevious: bool


class EventPage(BaseModel):
    data: list[EventSchema]
    pagination: PaginationSchema


class EventReport(BaseModel):
    eventId: int
    totalRegistered: int
    totalReserve: int
    totalCanceled: int
    totalAttended: int
    unregisteredGuestsAttended: int | None = None


class SystemReport(BaseModel):
    totalUsers: int
    activeUsers: int | None = None
    totalEvents: int
    publishedEvents: int | None = None
    totalRegistrations: int
    totalAttendances: int


class ExportFile(BaseModel):
    content: bytes
    contentType: str


# Wewnetrzne
class AttendanceRow(BaseModel):
    # gosc bez konta ma tylko imie i nazwisko, usuniety uzytkownik moze nie miec nic
    name: str | None = None
    surname: str | None = None
    username: str | None = None
    reserve: bool
    canceled: bool
    attended: bool
