from collections.abc import Generator
from functools import lru_cache
import os
from fastapi import Depends, Request, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .interfaces import ICategoryService, IEventService
from .repositories import CategoryRepository, EventRepository
from .services import CategoryService, EventService

# TODO: (ARCHITEKT) Korzystanie z innych modułów
from otherModules.stub_permissions import CurrentUser, IPermissions
from otherModules.stub_calendar import CalendarIntegrationService
from otherModules.stub_notifications import INotifTrigger

permissionModule = IPermissions()


@lru_cache(maxsize=1)
def getFallbackEngine() -> Engine:
    """Tworzy i przechowuje awaryjny silnik SQLAlchemy na podstawie zmiennej środowiskowej DATABASE_URL."""
    return create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


def resolveEngine(request: Request) -> Engine:
    """Zwraca silnik bazodanowy ze stanu aplikacji lub awaryjny silnik z `getFallbackEngine()`."""
    engine = getattr(request.app.state, "engine", None)
    if engine is not None:
        return engine
    return getFallbackEngine()


def getDb(request: Request) -> Generator[Session, None, None]:
    """Dostarcza sesję bazy danych dla pojedynczego żądania i zamyka ją po zakończeniu."""
    engine = resolveEngine(request)
    sessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = sessionFactory()
    try:
        yield db
    finally:
        db.close()


def getCategoryService(db: Session = Depends(getDb)) -> ICategoryService:
    """Tworzy instancję serwisu kategorii z repozytorium opartym o bieżącą sesję DB."""
    return CategoryService(repo=CategoryRepository(db))


def getEventService(db: Session = Depends(getDb)) -> IEventService:
    """Tworzy instancję serwisu wydarzeń z repozytoriami wydarzeń i kategorii."""
    return EventService(
        eventRepo=EventRepository(db),
        categoryRepo=CategoryRepository(db),
        permissions=permissionModule,
        notifTrigger=getNotifTrigger(),
    )


def getCalendarIntegrationService() -> CalendarIntegrationService:
    return CalendarIntegrationService()


def getNotifTrigger() -> INotifTrigger:
    return INotifTrigger()


# Sekcja odpowiedzialna za uprawnienia
bearerScheme = HTTPBearer(auto_error=False)


def extractBearerToken(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearerScheme),
) -> str:
    """Wyciąga token Bearer z nagłówka autoryzacji lub rzuca błąd 401, gdy jest niepoprawny."""
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token",
        )
    return credentials.credentials


def getCurrentUserId(token: str = Depends(extractBearerToken)) -> int:
    """Zwraca identyfikator aktualnie uwierzytelnionego użytkownika na podstawie tokenu."""
    user: CurrentUser = permissionModule.getCurrentUser(token)
    return user.id


def requirePermissions(*allowedPermissions: str):
    """Zwraca zależność FastApi wymagającą co najmniej jednego z podanych uprawnień."""
    allowed = set(allowedPermissions)

    def _dependency(userId: int = Depends(getCurrentUserId)) -> int:
        if not any(
            permissionModule.hasPermission(userId, permName) for permName in allowed
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Insufficient permissions",
            )
        return userId

    return _dependency


def getOptionalUserId(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearerScheme),
) -> int | None:
    """Zwraca ID użytkownika z tokenu lub `None` jeśli token nie został przesłany."""
    if credentials is None or not credentials.credentials:
        return None
    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token",
        )
    user: CurrentUser = permissionModule.getCurrentUser(credentials.credentials)
    return user.id
