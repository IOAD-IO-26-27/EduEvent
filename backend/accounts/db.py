from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from accounts import config

# TODO(architekci): backend/main.py tworzy własny engine z tego samego DATABASE_URL.
#  Przy spinaniu modułów można zostawić oba albo używać jednego wspólnego.
engine = create_engine(config.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def getSession():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
