from datetime import datetime
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from notification.dependencies import (
    get_current_user,
    get_mail_gateway,
    get_notification_repository,
    get_webhook_gateway,
)
from notification.interfaces import CurrentUser
from notification.routers import NotificationRouter, PushRouter, SettingsRouter

USER_ID = 1


class FakeRepository:
    """Repozytorium w pamięci, które zachowuje się jak NotificationRepository."""

    def __init__(self) -> None:
        self.users = {1, 2}
        self.user_emails: dict[int, str] = {
            1: "user1@eduevent.test",
            2: "user2@eduevent.test",
        }
        self.notifications: dict[int, dict[str, Any]] = {}
        self.user_notifications: dict[tuple[int, int], bool] = {}
        self.settings: dict[int, bool] = {}
        self.subscriptions: dict[str, dict[str, Any]] = {}
        self.commits = 0
        self.rollbacks = 0
        self.fail = False

    def _maybe_fail(self) -> None:
        if self.fail:
            raise RuntimeError("db error")

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1

    def add_notification(self, user_id: int, title: str, read: bool = False):
        nid = len(self.notifications) + 1
        self.notifications[nid] = {
            "id": nid,
            "title": title,
            "detail": "d",
            "timestamp": datetime(2026, 12, 1, 12, 0, nid),
        }
        self.user_notifications[(nid, user_id)] = read
        return nid

    def find_notifications_by_user_id(self, user_id, offset, limit):
        rows = [
            {**self.notifications[nid], "read": read}
            for (nid, uid), read in self.user_notifications.items()
            if uid == user_id
        ]
        rows.sort(key=lambda r: r["id"], reverse=True)
        return rows[offset : offset + limit]

    def count_notifications_by_user_id(self, user_id):
        return sum(1 for (_, u) in self.user_notifications if u == user_id)

    def update_read_flags(self, user_id, updates):
        self._maybe_fail()
        for item in updates:
            self.user_notifications[(item["notificationId"], user_id)] = item["read"]

    def create_notification_for_users(self, user_ids, title, detail=None):
        self._maybe_fail()
        nid = len(self.notifications) + 1
        self.notifications[nid] = {
            "id": nid,
            "title": title,
            "detail": detail,
            "timestamp": datetime(2026, 12, 1),
        }
        for uid in set(user_ids):
            self.user_notifications[(nid, uid)] = False
        return nid

    def get_settings(self, user_id):
        return self.settings.get(user_id, False)

    def save_settings(self, user_id, email_notifications):
        self._maybe_fail()
        self.settings[user_id] = email_notifications

    def get_users_with_email_enabled(self, user_ids):
        return [u for u in set(user_ids) if self.settings.get(u)]

    def get_opted_in_user_emails(self, user_ids):
        return [
            self.user_emails[u]
            for u in sorted(set(user_ids))
            if self.settings.get(u) and u in self.user_emails
        ]

    def save_push_subscription(self, user_id, endpoint, auth, p256dh):
        self._maybe_fail()
        self.subscriptions[endpoint] = {
            "user_id": user_id,
            "auth": auth,
            "p256dh": p256dh,
        }

    def update_push_subscription(self, user_id, old_endpoint, endpoint, auth, p256dh):
        self._maybe_fail()
        self.delete_push_subscription(user_id, old_endpoint)
        self.save_push_subscription(user_id, endpoint, auth, p256dh)

    def delete_push_subscription(self, user_id, endpoint):
        self._maybe_fail()
        sub = self.subscriptions.get(endpoint)
        if sub and sub["user_id"] == user_id:
            del self.subscriptions[endpoint]

    def get_push_subscriptions_by_user_ids(self, user_ids):
        return [
            {"endpoint": e, **s}
            for e, s in self.subscriptions.items()
            if s["user_id"] in user_ids
        ]

    def filter_registered_user_ids(self, user_ids):
        return [u for u in set(user_ids) if u in self.users]


class FakeMailGateway:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.calendar_invites: list[dict[str, Any]] = []

    def sendEmail(self, recipient: str, subject: str, bodyHtml: str) -> None:
        self.sent.append(
            {"recipient": recipient, "subject": subject, "bodyHtml": bodyHtml}
        )

    def sendCalendarInviteEmail(
        self, recipient: str, subject: str, bodyHtml: str, event: Any
    ) -> None:
        self.calendar_invites.append(
            {
                "recipient": recipient,
                "subject": subject,
                "bodyHtml": bodyHtml,
                "event": event,
            }
        )


class FakeWebhookGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def dispatchWebhook(self, eventType: str, payload: dict[str, Any]) -> None:
        self.calls.append((eventType, payload))


@pytest.fixture
def repo() -> FakeRepository:
    return FakeRepository()


@pytest.fixture
def mail() -> FakeMailGateway:
    return FakeMailGateway()


@pytest.fixture
def webhook() -> FakeWebhookGateway:
    return FakeWebhookGateway()


@pytest.fixture
def app(repo, mail, webhook) -> FastAPI:
    app = FastAPI()
    app.include_router(NotificationRouter)
    app.include_router(PushRouter)
    app.include_router(SettingsRouter)
    app.dependency_overrides[get_notification_repository] = lambda: repo
    app.dependency_overrides[get_mail_gateway] = lambda: mail
    app.dependency_overrides[get_webhook_gateway] = lambda: webhook
    return app


@pytest.fixture
def anon_client(app) -> TestClient:
    """Klient bez podmienionego uwierzytelniania (prawdziwy get_current_user)."""
    return TestClient(app)


@pytest.fixture
def client(app) -> TestClient:
    """Klient zalogowany jako użytkownik 1 (udawany provider JWT z M3)."""
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(id=USER_ID)
    return TestClient(app)
