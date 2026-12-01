# M5 — decyzje projektowe dotyczące styku z innymi modułami

Tam, gdzie prezentacje lub issues innych modułów są niespójne albo czegoś nie określają, przyjmujemy
rozwiązanie najlepsze dla całości i implementujemy je po stronie M5. Kontrakt opisany niżej jest wiążący
dla naszego kodu; inne moduły dostosowują się do niego.

Źródła: prezentacje M4, M5, M7; issues [#2](https://github.com/IOAD-IO-26-27/EduEvent/issues/2),
[#3](https://github.com/IOAD-IO-26-27/EduEvent/issues/3), [#4](https://github.com/IOAD-IO-26-27/EduEvent/issues/4),
[#7](https://github.com/IOAD-IO-26-27/EduEvent/issues/7); `db-init/db.sql` na `p1-external`.

## `ICalendarSync` (dla M4)

| # | Decyzja | Uzasadnienie |
|---|---|---|
| D1 | Kontrakt: `sync_event(user_id: int, event: EventData)` i `remove_event(user_id: int, event_id: int)`. Obie metody tylko kolejkują pracę i wracają natychmiast. | Zgodne z naszym diagramem klas i issue #4 §7 (wywołania asynchroniczne, nieblokujące). |
| D2 | `sync_event` jest idempotentne: pierwsze wywołanie tworzy wpis, każde kolejne go aktualizuje, `FAILED` jest ponawiane. Wywołanie dla użytkownika bez podłączonego kalendarza to brak operacji. | M4 może wołać `sync_event` „za często” (np. przy każdej edycji) bez skutków ubocznych. |
| D3 | `remove_event` jest idempotentne: brak zadania → nic; brak wpisu zewnętrznego → usunięcie samego zadania; 404/410 od dostawcy → sukces. | Bezpieczne wielokrotne wywołania przy anulowaniu, usunięciu i rezygnacji. |
| D4 | Oczekiwane miejsca wywołań w M4 (opisane w docstringu `ICalendarSync`): publikacja → `sync_event` dla organizatora; zapis na listę główną i awans z rezerwowej → `sync_event` dla uczestnika; zmiana terminu/danych → `sync_event` dla organizatora i aktywnych uczestników; rezygnacja → `remove_event` dla uczestnika; anulowanie/usunięcie → `remove_event` dla wszystkich zsynchronizowanych. | Issue #4 przewiduje wywołania tylko przy publikacji i zmianie terminu, a wtedy nie ma jeszcze uczestników. Dzięki D2/D3 M4 może bezpiecznie dołożyć brakujące wywołania. |
| D5 | Brak FK `calendar_sync_tasks.event_id → events.id`. | M4 fizycznie usuwa część wydarzeń (issue #4 §3); zadanie w tle musi wciąż znaleźć `external_event_id`, żeby usunąć wpis u dostawcy. |
| D6 | Wewnątrz procesu: identyfikatory `int`, daty `datetime`. | Zgodne z `db.sql` (`INT`, `TIMESTAMP`). Liczbowe znaczniki czasu dotyczą tylko JSON w REST. |
| D7 | Czas: daty bez strefy traktujemy jako **UTC**; daty ze strefą konwertujemy do UTC. Do dostawców wysyłamy `dateTime` + `timeZone: "UTC"` — Google i Outlook pokazują je w strefie użytkownika. | Znaczniki czasu jako liczby (epoch) w REST są z natury UTC, więc `TIMESTAMP` w bazie najprościej rozumieć jako UTC. Obsługa obu wariantów zabezpiecza przed błędem po stronie M4. |

## `IMailGateway`, `IWebhookGateway` (dla M3 i M7)

| # | Decyzja | Uzasadnienie |
|---|---|---|
| D8 | `IMailGateway` przyjmuje **adres e-mail** (`recipient: str`), nie `userId`. | M5 nie czyta tabeli `users` (izolacja modułów); M7 ma `User.email` w swoim modelu domenowym. |
| D9 | Treść przyjmujemy jako `body_html`. M5 sam generuje alternatywę tekstową (`multipart/alternative`). Jeśli przekazana treść nie zawiera znaczników HTML, traktujemy ją jako zwykły tekst (escapowanie + `<p>`). | Działa poprawnie zarówno z HTML, jak i z `body: string` z prezentacji M7. |
| D10 | `send_password_reset_email(email, reset_token)` — zgodnie z issue #3. Link: `{FRONTEND_BASE_URL}/reset-password?token=…` (stała `PASSWORD_RESET_PATH` w `config.py`). W treści informacja, że link jest ważny 15 minut. | Issue #2 nie podaje ścieżki; jedna stała w kodzie, łatwa do zmiany. 15 minut wynika z issue #3. |
| D11 | `send_calendar_invite_email(recipient, subject, body_html, event: EventData)` generuje `.ics` (`METHOD:REQUEST`, stały `UID` = `eduevent-{eventId}@…`, rosnący `SEQUENCE`) — zgodnie z issue #7. | Stały `UID` sprawia, że kolejne zaproszenia aktualizują ten sam wpis w kalendarzu Apple zamiast go duplikować. |
| D12 | `dispatch_webhook(event_type, payload)` zawsze wysyła na wszystkie adresy z konfiguracji (`WEBHOOK_URLS`), niezależnie od preferencji e-mail użytkownika. | Webhooki to zdarzenia systemowe; uzależnienie od `emailNotifications` w issue #7 to decyzja M7, nasza bramka jej nie powiela. |

## OAuth2 (dla M2)

| # | Decyzja | Uzasadnienie |
|---|---|---|
| D13 | `GET /integrations/oauth/{provider}/connect` wymaga `Authorization: Bearer` (weryfikacja przez `IPermissions.getCurrentUser` z M3) i zwraca JSON `{"authorizationUrl": "…"}`; przekierowanie wykonuje frontend. | Zgodne z naszym diagramem czynności („Zwróć adres strony zgody”); przejście przeglądarki nie wysyła nagłówka z tokenem. |
| D14 | Jednorazowy `state` w tabeli `oauth_states` (`state`, `user_id`, `provider`, `expires_at` = 10 min), usuwany przy `/callback`. | `callback` nie dostaje JWT — `state` identyfikuje użytkownika i chroni przed CSRF; tabela działa przy wielu procesach backendu. |
| D15 | `/callback` zawsze przekierowuje na `{FRONTEND_BASE_URL}/profile/settings?calendar=connected&provider=…` albo `?calendar=error&provider=…&reason=…`. | Issue #2 umieszcza łączenie kalendarzy na `/profile/settings`. |

## Wewnątrz M5

| # | Decyzja | Uzasadnienie |
|---|---|---|
| D16 | `calendar_sync_tasks` zawiera dodatkowo `attempts INT` i `last_error TEXT`; diagram klas uzupełniamy. | Issue #5 §2 wymaga zapisu liczby prób. |
| D17 | `CalendarSyncRepository` ma dodatkowo `delete_task(task)`; diagram klas uzupełniamy. | Maszyna stanowa usuwa zadanie przy `removeEvent`. |
| D18 | Szkielet `backend/integrations/` zgodny z diagramami klas: `EventData` w `common/models.py`, `ICalendarProvider` w `calendar/clients/base.py`, `mail/models.py` (`EmailMessage`, `Attachment`), konfiguracja dostawców OAuth w `oauth/providers.py`. | Jedna klasa `EventData` dla kalendarzy, `.ics` i e-maili, jak na diagramach. |
