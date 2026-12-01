import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from core.database import engine
from notification.routers import (
    NotificationRouter,
    PushRouter,
    SettingsRouter,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Successfully connected to the database.")
    except Exception as e:
        logger.error(f"Failed to connect to the database: {e}")

    yield


app = FastAPI(lifespan=lifespan)

app.include_router(NotificationRouter)
app.include_router(PushRouter)
app.include_router(SettingsRouter)


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}
