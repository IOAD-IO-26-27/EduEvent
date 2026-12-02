from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Table, Text
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    query_expression,
    relationship,
)

# id w bazie to INT. Liczba spoza zakresu w zapytaniu konczy sie bledem "integer
# out of range" (500), dlatego routery odrzucaja ja wczesniej z 422
MAX_DB_INT = 2_147_483_647

# 1970-01-01 .. 3000-01-01 w sekundach. Inaczej toDateTime rzuca OverflowError
# i wychodzi 500 zamiast 422. Rok 3000, bo dalej fromtimestamp nie dziala na Windowsie
MIN_TIMESTAMP = 0
MAX_TIMESTAMP = 32503680000

# Tabele M4 i M3 tylko czytamy. Mapujemy kolumny potrzebne do wyszukiwania
# i raportow, bez create_all i bez zapisu. Wlasna Base, zeby nie mieszac
# naszych klas z metadata innych modulow.


class Base(DeclarativeBase):
    pass


eventCategoryAssociations = Table(
    "event_category_associations",
    Base.metadata,
    Column("event_id", ForeignKey("events.id"), primary_key=True),
    Column("category_id", ForeignKey("event_categories.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(Text)
    name: Mapped[str | None] = mapped_column(Text)
    surname: Mapped[str | None] = mapped_column(Text)
    createTimestamp: Mapped[datetime] = mapped_column("create_timestamp", DateTime)


class LoginHistoryEntry(Base):
    __tablename__ = "login_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    userId: Mapped[int] = mapped_column("user_id", ForeignKey("users.id"))
    timestamp: Mapped[datetime] = mapped_column(DateTime)
    success: Mapped[bool] = mapped_column(Boolean)


class EventCategory(Base):
    __tablename__ = "event_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text)


class Event(Base):
    __tablename__ = "events"
    # attendance_code celowo pominiety, modul nigdy go nie zwraca

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    creatorId: Mapped[int] = mapped_column("creator_id", ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    startTimestamp: Mapped[datetime | None] = mapped_column("start_timestamp", DateTime)
    endTimestamp: Mapped[datetime | None] = mapped_column("end_timestamp", DateTime)
    locationName: Mapped[str | None] = mapped_column("location_name", Text)
    # GEOGRAPHY(POINT, 4326), a geoalchemy2 nie ma w requirements. Surowej wartosci
    # nie uzywamy, lat/lon repozytorium bierze w zapytaniu przez ST_Y/ST_X
    location: Mapped[str | None] = mapped_column(Text)
    seating: Mapped[int | None] = mapped_column(Integer)
    # z kolumny bierzemy tylko canceled, reszte stanow liczymy z dat
    state: Mapped[str] = mapped_column(Text)
    allowUnregistered: Mapped[bool] = mapped_column("allow_unregistered", Boolean)
    draft: Mapped[bool] = mapped_column(Boolean)

    categories: Mapped[list[EventCategory]] = relationship(
        secondary=eventCategoryAssociations, viewonly=True
    )

    # nie ma ich w tabeli, wylicza je zapytanie w EventSearchRepository.findPage
    currentState: Mapped[str | None] = query_expression()
    lat: Mapped[float | None] = query_expression()
    lon: Mapped[float | None] = query_expression()


class EventAttendance(Base):
    __tablename__ = "event_attendances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    eventId: Mapped[int] = mapped_column("event_id", ForeignKey("events.id"))
    # NULL dla gosci bez konta i dla usunietych uzytkownikow
    userId: Mapped[int | None] = mapped_column("user_id", ForeignKey("users.id"))
    name: Mapped[str | None] = mapped_column(Text)
    surname: Mapped[str | None] = mapped_column(Text)
    registerTimestamp: Mapped[datetime | None] = mapped_column(
        "register_timestamp", DateTime
    )
    reserve: Mapped[bool] = mapped_column(Boolean)
    canceled: Mapped[bool] = mapped_column(Boolean)
    # obecny = join_timestamp ustawiony
    joinTimestamp: Mapped[datetime | None] = mapped_column("join_timestamp", DateTime)
