import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def _build_database_url() -> str:
    raw_url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/eduevent",
    )
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


DATABASE_URL = _build_database_url()

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Bazowa klasa deklaratywna SQLAlchemy 2 dla modeli domenowych."""


def get_db() -> Generator[Session, None, None]:
    """Zależność FastAPI dostarczająca sesję bazy danych (ISQLPostGIS)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
