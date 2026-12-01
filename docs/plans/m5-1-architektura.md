# M5 §1 — Architektura, prywatny model danych i bezpieczeństwo

Źródło: [IOAD-IO-26-27/EduEvent#5](https://github.com/IOAD-IO-26-27/EduEvent/issues/5), sekcja 1.
Decyzje projektowe: [m5-decyzje.md](m5-decyzje.md).

## Zasady

1. **Izolacja.** Inne moduły importują wyłącznie z `integrations` (pakiet główny), nigdy z podpakietów.
   Tabele M5 są prywatne; M5 nie czyta tabel innych modułów — wszystkie dane dostaje w wywołaniach.
2. **Dwa rodzaje wejścia.** HTTP tylko dla OAuth2 (`/integrations/oauth/...`, dla M2). Reszta to interfejsy
   wywoływane w procesie: `ICalendarSync` (M4), `IMailGateway` (M3, M7), `IWebhookGateway` (M7).
3. **Nieblokowanie.** Metody interfejsów są zwykłymi (synchronicznymi) funkcjami, które tylko kolejkują pracę
   i od razu wracają — działają zarówno w `def`, jak i `async def` endpointach innych modułów. Kolejka i
   wykonywanie w tle to §2.
4. **Schemat bazy tylko w `db-init/db.sql`.** Modele ORM go odwzorowują, bez `create_all`.
5. **Zero sekretów w kodzie.** Cała konfiguracja ze zmiennych środowiskowych; tokeny OAuth2 szyfrowane w bazie.
6. **Prosty kod bez komentarzy.** Kod ma być jak najprostszy; wyjaśnienia są tylko w `docs/`.

## Co i gdzie

```
backend/
├── main.py                         # + app.include_router(integrations.router)
├── requirements.txt                # + httpx, cryptography
└── integrations/                   # Moduł 5
    ├── __init__.py                 # PUBLICZNE API: interfejsy, EventData, Provider, get_*(), router
    ├── config.py                   # stałe ze zmiennych środowiskowych (config.SMTP_HOST itd.)
    ├── dependencies.py             # jedna instancja każdego serwisu + get_calendar_sync / get_mail_gateway / get_webhook_gateway
    ├── router.py                   # APIRouter /integrations (dołącza router OAuth)
    ├── common/
    │   ├── models.py               # Provider (google|microsoft), EventData (wspólne DTO)
    │   ├── errors.py               # IntegrationError → TransientError, PermanentError → NoValidTokenError
    │   ├── db.py                   # ISQLPostGIS: engine, SessionLocal, Base ORM, utc_now()
    │   ├── crypto.py               # encrypt() / decrypt() tokenów OAuth2 (Fernet)
    │   ├── retry_policy.py         # RetryPolicy: maks. 3 próby przy TransientError (§2)
    │   ├── background.py           # run_in_background (§2)
    │   └── http.py                 # §2/§4 — wspólny klient httpx
    ├── oauth/
    │   ├── controller.py           # GET /{provider}/connect, /{provider}/callback (na razie 501) — §3
    │   ├── providers.py            # słownik PROVIDERS: adresy i scope'y Google / Microsoft
    │   ├── models.py               # encje OAuthToken, OAuthState
    │   ├── repository.py           # §3
    │   └── token_manager.py        # §3
    ├── calendar/
    │   ├── interface.py            # ICalendarSync
    │   ├── service.py              # CalendarIntegrationService — na razie loguje wywołania (§4)
    │   ├── models.py               # encja CalendarSyncTask, SyncStatus
    │   ├── repository.py           # §4
    │   └── clients/
    │       ├── base.py             # ICalendarProvider (async create/update/delete)
    │       ├── google.py           # §4
    │       └── outlook.py          # §4
    ├── ical/generator.py           # ICalGeneratorService.generate_ics_file (§5)
    ├── mail/
    │   ├── interface.py            # IMailGateway
    │   ├── service.py              # EmailService(smtp_gateway, ical_generator, retry_policy, frontend_base_url) (§6)
    │   ├── models.py               # EmailMessage, Attachment
    │   ├── templates.py            # password_reset_html (§6)
    │   └── smtp_gateway.py         # SMTPGateway(host, port, username, password, sender, timeout) (§6)
    └── webhooks/
        ├── interface.py            # IWebhookGateway
        ├── service.py              # WebhookService — na razie loguje wywołania (§7)
        ├── models.py               # encja WebhookNotification, WebhookStatus
        └── repository.py           # §7
db-init/db.sql                      # + oauth_tokens, oauth_states, calendar_sync_tasks, webhook_notifications
.env.example                        # + zmienne modułu 5
docker-compose.yaml                 # + przekazanie zmiennych modułu 5 do kontenera backend
```

Pliki opisane jako „§N” są puste albo mają na razie same sygnatury — wypełniane są w kolejnych sekcjach issue.
`dependencies.py` tworzy `EmailService` z prawdziwymi zależnościami (`SMTPGateway` z ustawień SMTP, `RetryPolicy`, `ICalGeneratorService`).

Sesja bazy danych: `with SessionLocal.begin() as session: ...` (commit po sukcesie, rollback po wyjątku).

## Jak inne moduły korzystają z M5

```python
from fastapi import Depends
from integrations import EventData, ICalendarSync, get_calendar_sync

@router.patch("/event/{id}")
def update_event(id: int, ..., calendar_sync: ICalendarSync = Depends(get_calendar_sync)):
    ...
    calendar_sync.sync_event(user_id, EventData(event_id=id, title=..., start_timestamp=..., end_timestamp=...))
```

Analogicznie `IMailGateway` / `get_mail_gateway` (M3, M7) i `IWebhookGateway` / `get_webhook_gateway` (M7).
Już teraz wywołania działają: serwisy przyjmują je i logują, więc moduły 3, 4 i 7 mogą integrować się przed
ukończeniem §3–§7, bez zmian po swojej stronie później.

## Kontrakty interfejsów

Opisy są tutaj, bo kod nie zawiera komentarzy.

**Wspólne dla wszystkich trzech interfejsów:** metody są zwykłymi funkcjami, które tylko przyjmują zlecenie
i od razu wracają (praca w tle — §2). Nie zgłaszają wyjątków związanych z usługami zewnętrznymi.

**`ICalendarSync`** (M4) — `sync_event(user_id, event: EventData)`, `remove_event(user_id, event_id)`
- obie metody można wołać wielokrotnie: `sync_event` tworzy albo aktualizuje wpis, `remove_event` bez wpisu nic nie robi;
- użytkownik bez podłączonego kalendarza jest pomijany;
- oczekiwane wywołania w M4: publikacja → `sync_event(organizator)`; zapis na listę główną / awans z rezerwowej →
  `sync_event(uczestnik)`; zmiana terminu lub danych → `sync_event` dla organizatora i aktywnych uczestników;
  rezygnacja → `remove_event(uczestnik)`; anulowanie / usunięcie → `remove_event` dla wszystkich.

**`IMailGateway`** (M3, M7) — `send_email(recipient, subject, body_html)`,
`send_password_reset_email(email, reset_token)`, `send_calendar_invite_email(recipient, subject, body_html, event)`
- adresat to adres e-mail (M5 nie czyta tabeli `users`);
- reset hasła wysyłany zawsze; o zgodzie `emailNotifications` decyduje M7;
- zaproszenie dostaje automatycznie wygenerowany załącznik `.ics`.

**`IWebhookGateway`** (M7) — `dispatch_webhook(event_type, payload: dict)`
- wysyłka HTTP POST (JSON) na każdy adres z `WEBHOOK_URLS`; bez adresów — brak operacji.

**`ICalendarProvider`** (wewnętrzny, §4) — `async create_event / update_event / delete_event`; `create_event` zwraca
identyfikator wpisu u dostawcy.

**`EventData`** — `event_id, title, description, start_timestamp, end_timestamp, location_name`; daty bez strefy = UTC.

## Prywatne tabele (`db-init/db.sql`)

| Tabela | Encja | Zawartość |
|---|---|---|
| `oauth_tokens` | `OAuthToken` | zaszyfrowane `access_token`, `refresh_token`, `expires_at`; unikalne `(user_id, provider)` |
| `oauth_states` | `OAuthState` | jednorazowy `state` procesu OAuth2 z `user_id`, `provider`, `expires_at` (D14) |
| `calendar_sync_tasks` | `CalendarSyncTask` | status `PENDING/SYNCED/FAILED`, `external_event_id` (mapowanie), `attempts`, `last_error`; unikalne `(user_id, event_id, provider)`; bez FK do `events` (D5) |
| `webhook_notifications` | `WebhookNotification` | `event_type`, `payload_json` (JSONB), `target_url`, status `PENDING/SENT/FAILED`, `retry_count`, `last_error` |

Konwencje jak w reszcie schematu: `INT GENERATED BY DEFAULT AS IDENTITY`, `CHECK (... IN (...))`,
`create_timestamp` / `last_update_timestamp`. Wszystkie czasy w UTC (`now() AT TIME ZONE 'utc'`).
`FK user_id → users ON DELETE CASCADE` — usunięcie konta usuwa jego tokeny i zadania.

## Konfiguracja (`.env.example`)

| Zmienna | Do czego |
|---|---|
| `FRONTEND_BASE_URL` | linki w e-mailach, przekierowanie po OAuth2 |
| `BACKEND_BASE_URL` | `redirect_uri` OAuth2 (`{BACKEND_BASE_URL}/integrations/oauth/{provider}/callback`) |
| `TOKEN_ENCRYPTION_KEY` | klucz Fernet do szyfrowania tokenów OAuth2 |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | aplikacja OAuth2 Google |
| `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET` | aplikacja OAuth2 Microsoft (konta prywatne i firmowe — tenant `common`) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM` | serwer SMTP z TLS (port 465 = TLS od początku, inny port = STARTTLS) |
| `WEBHOOK_URLS` | adresy webhooków, oddzielone przecinkami |

Brak danych OAuth2/SMTP nie blokuje startu backendu — błąd pojawia się dopiero przy użyciu danej integracji.
Ścieżka strony resetu hasła to stała `PASSWORD_RESET_PATH = "/reset-password"` w `config.py`. W Google Cloud i Azure trzeba zarejestrować `redirect_uri` jak wyżej.

## Stan §1 względem issue

- [x] Wydzielona struktura modułu z publicznymi endpointami OAuth2 i interfejsami `ICalendarSync`, `IMailGateway`, `IWebhookGateway`
- [x] Prywatne tabele: `oauth_tokens`, mapowanie `externalEventId` (w `calendar_sync_tasks`), `calendar_sync_tasks`, `webhook_notifications` (+ `oauth_states`)
- [x] Zmienne środowiskowe i `.env.example`: OAuth2 Google/Microsoft, SMTP, adres aplikacji
- [ ] Uruchomienie `db.sql` w Docker Compose (`docker compose down -v` i `up --build`, bo skrypty init działają tylko na pustym wolumenie)
