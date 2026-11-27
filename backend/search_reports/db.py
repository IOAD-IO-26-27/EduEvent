import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# w testach nie ma DATABASE_URL, a create_engine nie przyjmuje pustego napisu.
# Silnik i tak laczy sie z baza dopiero przy pierwszym zapytaniu
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://")

# TODO(architekci): main.py i M3 (accounts/db.py) tworza wlasne silniki z tego samego
#  DATABASE_URL. Docelowo jedna wspolna sesja dla wszystkich modulow, wtedy ten plik znika.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def getSession():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
