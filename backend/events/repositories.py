from sqlalchemy import select, delete, exists, func, MetaData, Table
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .models import (
    Event,
    EventCategory,
    EventAttendance,
    Location,
    event_category_associations,
)


class CategoryRepository:
    """Repozytorium obsługujące operacje bazodanowe na kategoriach wydarzeń."""

    def __init__(self, db: Session):
        """Inicjalizacja repozytorium aktywną sesją SQLAlchemy."""
        self.db = db

    def listAll(self) -> list[EventCategory]:
        """Zwraca wszystkie kategorie wydarzeń posortowane rosnąco po identyfikatorze."""
        stmt = select(EventCategory).order_by(EventCategory.id)

        return list(self.db.scalars(stmt).all())

    def addByNames(self, names: list[str]) -> list[str]:
        """Dodaje nowe kategorie po nazwach i zatwierdza transakcję. Odrzuca duplikaty kategorii."""
        if not names:
            return []

        # Sprawdzanie, które kategorie już istnieją
        existing = {item.name for item in self.listAll()}
        seenInBatch: set[str] = set()
        duplicates: list[str] = []

        # Sprawdzanie, czy nie występują duplikaty
        for name in names:
            if name in existing or name in seenInBatch:
                if name not in duplicates:
                    duplicates.append(name)
            seenInBatch.add(name)

        # Jeśli znaleziono duplikaty, to zwracamy błąd
        if duplicates:
            raise ValueError(f"Duplicated categories: {', '.join(duplicates)}")

        # Dodawanie kategorii do bazy danych
        addedNames: list[str] = []
        for name in names:
            self.db.add(EventCategory(name=name))
            addedNames.append(name)

        # Jeśli dodano choć jedną kategorię
        if addedNames:
            self.db.commit()

        return addedNames

    def deleteByNames(self, names: list[str]) -> list[str]:
        """Usuwa kategorie o podanych nazwach, zatwierdza transakcję i zwraca ich nazwy."""
        if not names:
            return []

        # Wyciąganie kategorii do usunięcia
        stmt = (
            select(EventCategory)
            .where(EventCategory.name.in_(names))
            .order_by(EventCategory.id)
        )
        items = list(self.db.scalars(stmt).all())
        deletedNames = [item.name for item in items]

        # Iterowanie po kategoriach i ich usuwanie z bazy danych
        for item in items:
            self.db.delete(item)
        self.db.commit()

        return deletedNames


class EventRepository:
    """Repozytorium obsługujące operacje bazodanowe na wydarzeniach oraz zapisach uczestników."""

    def __init__(self, db: Session):
        """Inicjalizacja repozytorium aktywną sesją SQLAlchemy."""
        self.db = db

    def setLocationPoint(self, event: Event, lat: float, lon: float) -> None:
        """Ustawia współrzędne geograficzne wydarzenia jako obiekt `Location`."""
        event.location = Location(lat=lat, lon=lon)

    def hasActiveAttendees(self, eventId: int) -> bool:
        """Sprawdzam czy wydarzenie ma jakiekolwiek nieanulowane zapisy, w tym na liście rezerwowej."""
        stmt = select(
            exists().where(
                EventAttendance.event_id == eventId,
                EventAttendance.canceled.is_(False),
            )
        )
        return bool(self.db.scalar(stmt))

    def createDraft(self, event: Event) -> Event:
        """Zapisuje nowy szkic wydarzenia w bazie, mapując błędy integralności na `ValueError`."""
        self.db.add(event)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            message = str(exc.orig) if exc.orig is not None else str(exc)
            if "events_creator_id_fkey" in message or "creator_id" in message:
                raise ValueError(
                    f"Organizer (creator_id={event.creator_id}) does not exist in the table 'users'"
                ) from exc
            raise ValueError(f"Invalid reference when saving event: {message}") from exc
        self.db.refresh(event)

        return event

    def getById(self, eventId: int) -> Event | None:
        """Pobiera wydarzenie o podanym ID lub zwraca `None` jeśli nie istnieje."""
        stmt = select(Event).where(Event.id == eventId)
        return self.db.scalars(stmt).first()

    def update(self, event: Event) -> Event:
        """Zapisuje zmiany istniejącego wydarzenia, zatwierdza transakcję i odświeża encję."""
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete(self, event: Event) -> None:
        """Usuwa powiązania z kategoriami oraz samo wydarzenie, a następnie zatwierdza transakcję."""
        self.db.execute(
            delete(event_category_associations).where(
                event_category_associations.c.event_id == event.id
            )
        )
        self.db.delete(event)
        self.db.commit()

    def getByIdForUpdate(self, eventId: int) -> Event | None:
        """Pobiera wydarzenie o podanym ID z blokadą wiersza do aktualizacji."""
        stmt = select(Event).where(Event.id == eventId).with_for_update()
        return self.db.scalars(stmt).first()

    def getUserAttendance(self, eventId: int, userId: int) -> EventAttendance | None:
        """Pobiera wpis zapisu danego użytkownika na dane wydarzenie."""
        stmt = select(EventAttendance).where(
            EventAttendance.event_id == eventId, EventAttendance.user_id == userId
        )
        return self.db.scalars(stmt).first()

    def countMainAttendees(self, eventId: int) -> int:
        """Zlicza aktywnych uczestników z listy głównej (bez listy rezerwowej i anulowanych)."""
        stmt = select(func.count(EventAttendance.id)).where(
            EventAttendance.event_id == eventId,
            EventAttendance.reserve.is_(False),
            EventAttendance.canceled.is_(False),
        )
        return int(self.db.scalar(stmt) or 0)

    def getFirstReserveAttendance(self, eventId: int) -> EventAttendance | None:
        """Zwraca najwcześniej aktywny wpis z listy rezerwowej z blokadą wiersza."""
        stmt = (
            select(EventAttendance)
            .where(
                EventAttendance.event_id == eventId,
                EventAttendance.reserve.is_(True),
                EventAttendance.canceled.is_(False),
            )
            .order_by(
                EventAttendance.register_timestamp.asc(), EventAttendance.id.asc()
            )
            .with_for_update()
        )
        return self.db.scalars(stmt).first()

    def commitTransaction(self) -> None:
        """Zatwierdza bieżącą transakcję na bazie danych."""
        self.db.commit()

    def rollbackTransaction(self) -> None:
        """Wycofuje zmiany w bieżącej transakcji bazy danych."""
        self.db.rollback()

    def listAttendancesByEventId(self, eventId: int) -> list[EventAttendance]:
        """Zwraca listę nieanulowanych zapisów/obecności na wydarzenie posortowaną po ID wydarzenia."""
        stmt = (
            select(EventAttendance)
            .where(
                EventAttendance.event_id == eventId,
                EventAttendance.canceled.is_(False),
            )
            .order_by(EventAttendance.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def getUserDetailsById(self, userId: int) -> tuple[str, str, str] | None:
        """Pobiera krotkę `(username, name, surname)` użytkownika z tabeli `users` lub zwraca `None`."""
        user_table = Table("users", MetaData(), autoload_with=self.db.bind)
        stmt = select(
            user_table.c.username, user_table.c.name, user_table.c.surname
        ).where(user_table.c.id == userId)

        row = self.db.execute(stmt).first()
        if row is None:
            return None
        return (row.username, row.name, row.surname)

    def addAttendance(self, attendance: EventAttendance) -> EventAttendance:
        """Dodaje nowy wpis obecności/zapisu i wykonuje `flush()` w celu nadania ID."""
        self.db.add(attendance)
        self.db.flush()
        return attendance
