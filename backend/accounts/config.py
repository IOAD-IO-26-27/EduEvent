import os

DATABASE_URL = os.environ.get("DATABASE_URL", "")

# TODO(architekci): PEPPER jest w .env.example, ale docker-compose.yaml
#  nie przekazuje go do kontenera backendu (brak w sekcji environment usługi backend).
#  Prosimy o dopisanie "- PEPPER=${PEPPER}". Bez tego hasła są haszowane bez peppera.
PEPPER = os.environ.get("PEPPER", "")

# TODO(architekci): w .env.example nie ma klucza do podpisywania tokenów JWT.
#  Proponujemy zmienną JWT_SECRET (w .env.example i w docker-compose.yaml).
#  Do tego czasu używany jest poniższy klucz testowy - nie może zostać na produkcji.
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me-dev-secret-change-me")
JWT_ALGORITHM = "HS256"

# TODO(architekci): wymagania nie określają czasu życia tokenów.
#  Wartości poniżej to nasza propozycja do uzgodnienia.
ACCESS_TOKEN_MINUTES = 15
REFRESH_TOKEN_DAYS = 7

# TODO(architekci): ERD mówi tylko o blokadzie po "wielu próbach w krótkim czasie".
#  Próg (liczba nieudanych prób) i okno czasowe to nasza propozycja do uzgodnienia.
LOGIN_LOCK_THRESHOLD = 5
LOGIN_LOCK_WINDOW_MINUTES = 15

LOGIN_HISTORY_LIMIT = 50  # ERD: ok. 50 ostatnich wpisów na użytkownika
PASSWORD_RESET_VALID_MINUTES = 15  # openapi.yml: żądanie resetu ważne 15 minut

# TODO(architekci): ERD mówi o przechowywaniu "kilku ostatnich" żądań resetu hasła.
#  Liczba poniżej to nasza propozycja do uzgodnienia.
PASSWORD_RESET_HISTORY_LIMIT = 5
