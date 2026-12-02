from enum import Enum
from pydantic import BaseModel, ConfigDict, model_validator
from pydantic.alias_generators import to_camel

# TODO: (ARCHITEKT) Kwestia ustalenia, czy tutaj może zostać snake_case ze względu na nazewnictwo kolumn w bazie danych.
# TODO: (ARCHITEKT) Obecne podejście umożliwia przyjęcie pola `start_timestamp` jak i `startTimestamp` w żądaniu, więc jest uniwersalne.


class CamelModel(BaseModel):
    """Automatyczne mapowanie nazwy pól między snake_case a camelCase."""

    model_config = ConfigDict(
        from_attributes=True, alias_generator=to_camel, populate_by_name=True
    )


class EventState(str, Enum):
    """Dostępne stany cyklu życia wydarzenia."""

    UPCOMING = "upcoming"
    ACTIVE = "active"
    COMPLETE = "complete"
    CANCELED = "canceled"


class LocationDTO(CamelModel):
    """Współrzędne geograficzne lokalizacji wydarzenia."""

    lat: float
    lon: float


class EventDTO(CamelModel):
    """Pełny model danych wydarzenia używany przy tworzeniu szkicu i pobieraniu szczegółów."""

    model_config = ConfigDict(
        from_attributes=True, alias_generator=to_camel, populate_by_name=True
    )

    id: int | None = None
    title: str
    description: str | None = None
    start_timestamp: int | None = None
    end_timestamp: int | None = None
    location_name: str | None = None
    location: LocationDTO | None = None
    category: list[str] = []
    seating: int | None = None
    state: EventState = EventState.UPCOMING
    allow_unregistered: bool = False
    draft: bool = True
    organizer_user_id: int
    attendance_code: str | None = None


class EventPublicDTO(CamelModel):
    """Widok szczegółów wydarzenia dla użytkowników bez uprawnień organizatora/administratora."""

    id: int | None = None
    title: str
    description: str | None = None
    start_timestamp: int | None = None
    end_timestamp: int | None = None
    location_name: str | None = None
    location: LocationDTO | None = None
    category: list[str] = []
    seating: int | None = None
    state: EventState = EventState.UPCOMING
    allow_unregistered: bool = False
    draft: bool = True
    organizer_user_id: int


class LocationPatchDTO(CamelModel):
    """Współrzędne geograficzne przekazywane przy częściowej aktualizacji wydarzenia."""

    lat: float
    lon: float


class EventPatchDTO(CamelModel):
    """Model częściowej aktualizacji wydarzenia."""

    title: str | None = None
    description: str | None = None
    start_timestamp: int | None = None
    end_timestamp: int | None = None
    location_name: str | None = None
    location: LocationPatchDTO | None = None
    seating: int | None = None
    state: str | None = None
    allow_unregistered: bool | None = None
    subscriber_group: int | None = None
    category: list[str] | None = None
    organizer_user_id: int | None = None
    attendance_code: str | None = None


class AttendanceMarkItemDTO(CamelModel):
    """Pojedyncza pozyzja oznaczania obecności użytkownika przez organizatora lub administratora."""

    user_id: int
    attendance: bool


class AttendanceUserInfoDTO(CamelModel):
    """Podstawowe dane zarejestrowanego uczestnika widoczne na liście obecności."""

    id: int
    username: str
    name: str | None = None
    surname: str | None = None


class RegisteredAttendanceItemDTO(CamelModel):
    """Pozycja na liście obecności dla zarejestrowanego użytkownika."""

    user: AttendanceUserInfoDTO
    is_reserve: bool
    register_timestamp: int
    join_timestamp: int | None = None


class UnregisteredAttendanceItemDTO(CamelModel):
    """Pozycja na liście obecności dla uczestnika niezarejestrowanego (po kodzie obecności)"""

    name: str | None = None
    surname: str | None = None
    join_timestamp: int


AttendanceListItemDTO = RegisteredAttendanceItemDTO | UnregisteredAttendanceItemDTO


class UserAttendanceStatusDTO(CamelModel):
    """Status zapisu i potwierdzenia obecności bieżącego użytkownika na wydarzeniu."""

    is_reserve: bool
    attendance_marked: bool


class AttendanceByCodeDTO(CamelModel):
    """Dane wejściowe do potwierdzenia obecności za pomocą kodu wydarzenia."""

    attendance_code: str
    name: str | None = None
    surname: str | None = None

    @model_validator(mode="after")
    def validateGuestFields(self) -> "AttendanceByCodeDTO":
        # Sprawdzanie, czy podano `name` oraz `surname` naraz i czy kod obecności nie jest pusty
        hasName = self.name is not None and self.name.strip() != ""
        hasSurname = self.surname is not None and self.surname.strip() != ""
        if hasName != hasSurname:
            raise ValueError(
                "Both 'name' and 'surname' must be provided for anonymous attendance"
            )
        if not self.attendance_code or not self.attendance_code.strip():
            raise ValueError("'attendanceCode' cannot be empty")
        return self
