from abc import ABC, abstractmethod
from .schemas import (
    EventDTO,
    AttendanceMarkItemDTO,
    AttendanceListItemDTO,
    UserAttendanceStatusDTO,
    AttendanceByCodeDTO,
)
from .models import Event


class ICategoryService(ABC):
    @abstractmethod
    def getAllCategories(self) -> list[str]:
        """Zwraca listę nazw wszystkich kategorii."""

    @abstractmethod
    def addCategories(self, categories: list[str]) -> list[str]:
        """Dodaje nowe kategorie i zwraca aktualną listę nazw."""

    @abstractmethod
    def deleteCategories(self, categories: list[str]) -> list[str]:
        """Usuwa wskazane kategorie i zwraca pozostałe nazwy."""


class IEventService(ABC):
    @abstractmethod
    def createEventDraft(self, eventData: EventDTO, userId: int) -> EventDTO:
        """Tworzy szkic wydarzenia (draft=True)."""

    @abstractmethod
    def updateEvent(self, eventId: int, eventData: EventDTO, userId: int) -> EventDTO:
        """Aktualizuje dane istniejącego wydarzenia."""

    @abstractmethod
    def deleteEvent(self, eventId: int, userId: int) -> Event:
        """Usuwa wydarzenie."""

    @abstractmethod
    def publishEvent(self, eventId: int, userId: int) -> Event:
        """Waliduje i publikuje wydarzenie (draft=False)."""

    @abstractmethod
    def getEvent(self, eventId: int, userId: int | None = None) -> EventDTO:
        """Zwraca szczegóły wydarzenia."""

    @abstractmethod
    def getAttendanceList(self, eventId: int) -> list[AttendanceListItemDTO]:
        """Zwraca listę zapisów i obecności na wydarzenie."""

    @abstractmethod
    def updateAttendance(
        self, eventId: int, userId: int, attendanceUpdates: list[AttendanceMarkItemDTO]
    ) -> None:
        """Aktualizuje statusy zapisów/obecności dla wydarzenia."""

    @abstractmethod
    def getUserAttendance(
        self, eventId: int, userId: int
    ) -> UserAttendanceStatusDTO | None:
        """Zwraca zapis wskazanego użytkownika na wydarzenie."""

    @abstractmethod
    def registerUserAttendance(self, eventId: int, userId: int) -> bool:
        """Rejestruje uczestnika (również bez konta, jeśli dozwolone)"""

    @abstractmethod
    def cancelUserAttendance(self, eventId: int, userId: int) -> None:
        """Anuluje zapis użytkownika na wydarzenie."""

    @abstractmethod
    def setAttendanceByCode(
        self, event_id: int, payload: AttendanceByCodeDTO, userId: int | None = None
    ) -> None:
        """Potwierdza obecność na podstawie kodu wydarzenia."""
