import logging
import os
import secrets

logger = logging.getLogger(__name__)


def _readInt(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    try:
        return int(value)
    except ValueError:
        logger.warning(
            "Zmienna %s=%r nie jest liczbą – używam %s.", name, value, default
        )
        return default


# Baza danych
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# Hasła
# TODO(architekci): PEPPER jest w .env.example, ale docker-compose.yaml nie przekazuje go do kontenera backendu (sekcja environment). Prosimy o dopisanie "- PEPPER=${PEPPER}" w usłudze backend.
PEPPER = os.environ.get("PEPPER", "")
if not PEPPER:
    logger.warning("Brak zmiennej PEPPER – hasła są haszowane bez peppera.")

# Tokeny JWT
# TODO(architekci): w .env.example brakuje klucza do podpisywania tokenów JWT. Proponujemy zmienną JWT_SECRET (w .env.example i w docker-compose.yaml). Bez niej klucz jest losowany przy każdym starcie, więc po restarcie backendu wszystkie wydane tokeny przestają być ważne.
JWT_SECRET = os.environ.get("JWT_SECRET", "")
if not JWT_SECRET:
    logger.warning("Brak zmiennej JWT_SECRET – używam losowego klucza.")
    JWT_SECRET = secrets.token_urlsafe(64)
JWT_ALGORITHM = "HS256"

# TODO(architekci): czasy życia tokenów nie są określone w wymaganiach – poniższe wartości to placeholdery do uzgodnienia.
ACCESS_TOKEN_MINUTES = _readInt("ACCESS_TOKEN_MINUTES", 15)
REFRESH_TOKEN_DAYS = _readInt("REFRESH_TOKEN_DAYS", 7)

# Blokada konta
# TODO(architekci): ERD mówi tylko o "wielu próbach w krótkim czasie". Próg i okno czasowe to placeholdery do uzgodnienia.
LOGIN_LOCK_THRESHOLD = _readInt("LOGIN_LOCK_THRESHOLD", 5)
LOGIN_LOCK_WINDOW_MINUTES = _readInt("LOGIN_LOCK_WINDOW_MINUTES", 15)

# Wartości z ERD / openapi.yml
LOGIN_HISTORY_LIMIT = 50  # ERD: ok. 50 ostatnich wpisów historii logowań
PASSWORD_RESET_VALID_MINUTES = 15  # openapi.yml: żądanie ważne 15 minut
