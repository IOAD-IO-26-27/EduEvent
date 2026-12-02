from datetime import datetime
from dataclasses import dataclass
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Table,
    Text,
    TypeDecorator,
    cast,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# TODO: (ARCHITEK) Kwestia ustalenia, czy tutaj może zostać snake_case ze względu na nazewnictwo kolumn w bazie danych.


@dataclass
class Location:
    """Reprezentacja punktu geograficznego w układzie WGS84 (szerokość i długość geograficzna)."""

    lat: float
    lon: float


class GeographyPointType(TypeDecorator):
    """Niestandardowy typ SQLAlchemy mapujący obiekt `Location` na punkt geograficzny w bazie danych."""

    impl = Text
    cache_ok = True

    def bind_expression(self, bindvalue):
        """Konwertuje parametr zapytania do typu geograficznego w bazie `ST_GeogFromText`."""
        return func.ST_GeogFromText(bindvalue)

    def column_expression(self, col):
        """Rzutuje kolumnę geograficzną na tekst reprezentacji WKT `ST_AsText`."""
        return cast(func.ST_AsText(col), Text)

    def process_bind_param(self, value: Location | None, dialect):
        """Serializuje `Location` do formatu EWKT `SRID=4326;POINT(lon lat)` przy zapisie."""
        if value is None:
            return None
        # PostGIS oczekuje kolejności: długość (longitude), szerokość (latitude)
        return f"SRID=4326;POINT({value.lon} {value.lat})"

    def process_result_value(self, value: str | None, dialect) -> Location | None:
        """Deserializuje wartość tekstową punktu `POINT(lon lat) do obiektu `Location`.`"""
        if not value:
            return None

        # Z postaci `POINT(lon lat)` wycinamy nawiasy i dzielimy na dwie liczby
        inner = value.split("(", 1)[1].split(")", 1)[0].strip()
        lon_str, lat_str = inner.split()
        return Location(lat=float(lat_str), lon=float(lon_str))


class Base(DeclarativeBase):
    """Bazowa klasa deklaratywna dla modeli ORM SQLAlchemy."""

    pass


class EventCategory(Base):
    """Model kategorii przypisywanych do wydarzeń."""

    __tablename__ = "event_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)


event_category_associations = Table(
    "event_category_associations",
    Base.metadata,
    Column(
        "event_id",
        Integer,
        ForeignKey("events.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "category_id",
        Integer,
        ForeignKey("event_categories.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Event(Base):
    """Model ORM wydarzenia wraz z metadanymi, lokalizacją, czasem i listą kategorii."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    creator_id: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_timestamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_timestamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    location_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(GeographyPointType(), nullable=True)
    seating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    state: Mapped[str] = mapped_column(Text, nullable=False, default="upcoming")
    allow_unregistered: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    draft: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    subscriber_group: Mapped[int | None] = mapped_column(Integer, nullable=True)

    categories: Mapped[list[EventCategory]] = relationship(
        secondary=event_category_associations
    )

    attendance_code: Mapped[str | None] = mapped_column(Text, nullable=False)

    def validateForPublishing(self) -> list[str]:
        """Sprawdza kompletność wymaganych pól przed publikacją wydarzenia. Zwracana jest lista brakujących pól."""
        missing: list[str] = []

        if not self.description or not self.description.strip():
            missing.append("description")
        if self.start_timestamp is None:
            missing.append("startTime")
        if self.end_timestamp is None or (
            self.start_timestamp is not None
            and self.end_timestamp <= self.start_timestamp
        ):
            missing.append("endTime")
        if (
            self.location is None
            or not self.location_name
            or not self.location_name.strip()
        ):
            missing.append("location")
        if not self.categories:
            missing.append("category")
        if self.seating is not None and self.seating <= 0:
            missing.append("capacity")

        return missing


class EventAttendance(Base):
    """Model ORM zapisu oraz potwierdzania obecności uczestnika (zarejestrowanego lub gościa)."""

    __tablename__ = "event_attendances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    name: Mapped[str | None] = mapped_column(Text, nullable=True)
    surname: Mapped[str | None] = mapped_column(Text, nullable=True)
    register_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    register_method_id: Mapped[int | None] = mapped_column(
        Integer,
        # ForeignKey("event_attendance_register_methods.id"),
        nullable=True,
    )
    reserve: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    canceled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    join_timestamp: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
