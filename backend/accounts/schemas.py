from datetime import datetime, timezone
from pydantic import BaseModel, EmailStr, Field


# TODO(architekci): openapi.yml podaje znaczniki czasu jako "number", ale nie mówi,
#  w jakiej jednostce. Przyjmujemy sekundy (unix timestamp).
#  Jeśli frontend oczekuje milisekund, wystarczy zmienić dwie funkcje poniżej.
def toTimestamp(value: datetime | None) -> float | None:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).timestamp()


def fromTimestamp(value: float | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value, timezone.utc).replace(tzinfo=None)


# Żądania
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    username: str
    name: str | None = None
    surname: str | None = None


class RefreshRequest(BaseModel):
    refreshToken: str


class ResetRequest(BaseModel):
    email: EmailStr


class ResetConfirm(BaseModel):
    requestId: str
    newPassword: str


class UserUpdate(BaseModel):
    name: str | None = None
    surname: str | None = None
    profileUrl: str | None = None
    description: str | None = None


class AdminUserUpdate(BaseModel):
    allowLogin: bool | None = None
    email: EmailStr | None = None
    username: str | None = None
    name: str | None = None
    surname: str | None = None
    permissions: list[str] | None = None


class UserFilter(BaseModel):
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=100)
    startCreateDate: float | None = None
    endCreateDate: float | None = None
    startDeactivationDate: float | None = None
    endDeactivationDate: float | None = None
    startLastActivityDate: float | None = None
    endLastActivityDate: float | None = None
    loginDisabled: bool | None = None
    username: str | None = None
    name: str | None = None
    surname: str | None = None
    permissions: list[str] = []


# Odpowiedzi
class TokenPair(BaseModel):
    accessToken: str
    refreshToken: str


class UserProfile(BaseModel):
    username: str
    name: str | None = None
    surname: str | None = None
    profileUrl: str | None = None
    description: str | None = None


class PublicProfile(BaseModel):
    username: str
    name: str | None = None
    surname: str | None = None
    profileUrl: str | None = None
    description: str | None = None


class UserAdminView(BaseModel):
    userId: int
    email: str | None = None
    allowLogin: bool | None = None
    username: str
    name: str | None = None
    surname: str | None = None
    profileUrl: str | None = None
    description: str | None = None
    createTimestamp: float
    deactivateTimestamp: float | None = None
    lastUpdateTimestamp: float


class LoginEntry(BaseModel):
    method: str
    timestamp: float
    success: bool


class UserSchema(BaseModel):
    id: int
    email: str
    username: str
    name: str | None = None
    surname: str | None = None
    profileUrl: str | None = None
    description: str | None = None
    createTimestamp: float | None = None
    lastUpdateTimestamp: float | None = None


class AdminUserDetails(BaseModel):
    user: UserSchema | None = None
    allowLogin: bool | None = None
    permissions: list[str] | None = None
    groups: list[int] | None = None


# Wewnętrzne
class CurrentUser(BaseModel):
    id: int
    permissions: set[str] = set()


class TokenClaims(BaseModel):
    sub: int
    exp: datetime
