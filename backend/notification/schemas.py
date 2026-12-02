from pydantic import BaseModel, ConfigDict, Field


class _CamelModel(BaseModel):
    """Bazowy schemat DTO: pola w camelCase zgodne z openapi.yml."""

    model_config = ConfigDict(populate_by_name=True)


# --- Paginacja i powiadomienia ------------------------------------------


class PaginationSchema(_CamelModel):
    page: int
    size: int = Field(le=100)
    totalItems: int
    totalPages: int
    hasNext: bool
    hasPrevious: bool


class NotificationItem(_CamelModel):
    id: int | None = None
    title: str
    description: str | None = None
    timestamp: int
    read: bool


class NotificationPage(_CamelModel):
    data: list[NotificationItem]
    pagination: PaginationSchema


class NotificationReadUpdate(_CamelModel):
    """Pojedyncza zmiana flagi `read` (PATCH przyjmuje listę takich obiektów)."""

    notificationId: int
    read: bool


# --- Ustawienia ----------------------------------------------------------


class UserSettingsRead(_CamelModel):
    emailNotifications: bool


class UserSettingsUpdate(_CamelModel):
    emailNotifications: bool | None = None


# --- Web Push ------------------------------------------------------------


class PushKeys(_CamelModel):
    auth: str = Field(min_length=1)
    p256dh: str = Field(min_length=1)


class PushSubCreate(_CamelModel):
    endpoint: str = Field(min_length=1)
    keys: PushKeys


class PushSubUpdate(_CamelModel):
    oldEndpoint: str = Field(min_length=1)
    subscription: PushSubCreate
