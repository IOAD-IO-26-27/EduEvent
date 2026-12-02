from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pywebpush import WebPushException

from notification.interfaces import EventData
from notification.services.dispatcher_service import DispatcherService
from notification.vapid import (
    SubscriptionExpiredError,
    VapidConfig,
    send_web_push_notification,
)


@pytest.fixture
def dispatcher(repo, mail, webhook):
    return DispatcherService(
        repository=repo, mail_gateway=mail, webhook_gateway=webhook
    )


def test_creates_in_app_notification_for_registered_users(dispatcher, repo):
    dispatcher.handle_event_trigger(1, "registered", [1, 2])
    assert repo.count_notifications_by_user_id(1) == 1
    assert repo.count_notifications_by_user_id(2) == 1
    assert repo.commits == 1


def test_ignores_unregistered_guests(dispatcher, repo, mail):
    dispatcher.handle_event_trigger(1, "registered", [999])
    assert repo.notifications == {}
    assert mail.sent == []
    assert mail.calendar_invites == []


def test_email_only_for_opted_in_users(dispatcher, repo, mail):
    repo.settings[1] = True
    dispatcher.handle_event_trigger(1, "registered", [1, 2])
    assert len(mail.sent) == 1
    assert mail.sent[0]["recipient"] == "user1@eduevent.test"
    assert "<h2>" in mail.sent[0]["bodyHtml"]
    assert mail.calendar_invites == []


def test_calendar_invite_delegated_when_event_has_timestamps(dispatcher, repo, mail):
    repo.settings[1] = True
    event = EventData(
        event_id=42,
        title="Konferencja AI",
        description="Opis wydarzenia",
        start_timestamp=1767225600,
        end_timestamp=1767229200,
        location_name="Aula A1",
    )
    dispatcher.handle_event_trigger(
        42, "attendance.registered", [1, 2], event_data=event
    )
    assert mail.sent == []
    assert len(mail.calendar_invites) == 1
    invite = mail.calendar_invites[0]
    assert invite["recipient"] == "user1@eduevent.test"
    assert invite["event"].eventId == 42
    assert invite["event"].title == "Konferencja AI"
    assert invite["event"].locationName == "Aula A1"
    assert invite["event"].startTimestamp == datetime.fromtimestamp(
        1767225600, tz=timezone.utc
    )
    assert invite["event"].endTimestamp == datetime.fromtimestamp(
        1767229200, tz=timezone.utc
    )


def test_no_email_when_nobody_opted_in(dispatcher, mail):
    dispatcher.handle_event_trigger(1, "registered", [1, 2])
    assert mail.sent == []
    assert mail.calendar_invites == []


def test_webhook_always_delegated(dispatcher, webhook):
    dispatcher.handle_event_trigger(7, "event.canceled", [])
    assert webhook.calls[0][0] == "event.canceled"
    assert webhook.calls[0][1]["eventId"] == 7


def test_db_error_rolls_back(dispatcher, repo):
    repo.fail = True
    with pytest.raises(RuntimeError):
        dispatcher.handle_event_trigger(1, "registered", [1])
    assert repo.rollbacks == 1


def test_web_push_is_sent(dispatcher, repo):
    sent = []
    dispatcher.push_sender = lambda sub, payload: sent.append((sub, payload))
    repo.subscriptions["https://push/1"] = {
        "user_id": 1,
        "auth": "a",
        "p256dh": "b",
    }
    dispatcher.handle_event_trigger(1, "registered", [1])
    assert len(sent) == 1
    assert sent[0][0]["endpoint"] == "https://push/1"


def test_web_push_dispatched_to_multiple_devices(dispatcher, repo):
    sent_endpoints: set[str] = set()
    dispatcher.push_sender = lambda sub, payload: sent_endpoints.add(sub["endpoint"])
    repo.subscriptions["https://push/laptop"] = {
        "user_id": 1,
        "auth": "a1",
        "p256dh": "p1",
    }
    repo.subscriptions["https://push/phone"] = {
        "user_id": 1,
        "auth": "a2",
        "p256dh": "p2",
    }
    dispatcher.handle_event_trigger(1, "registered", [1])
    assert sent_endpoints == {"https://push/laptop", "https://push/phone"}


def test_web_push_removes_expired_subscription(dispatcher, repo):
    def _fail_expired(sub, payload):
        raise SubscriptionExpiredError("410 Gone")

    dispatcher.push_sender = _fail_expired
    repo.subscriptions["https://push/stale"] = {
        "user_id": 1,
        "auth": "a",
        "p256dh": "b",
    }
    dispatcher.handle_event_trigger(1, "registered", [1])
    assert "https://push/stale" not in repo.subscriptions


def test_vapid_sender_calls_pywebpush_with_keys():
    sub = {
        "endpoint": "https://fcm.googleapis.com/fcm/send/dev-1",
        "p256dh": "pub-key-123",
        "auth": "auth-secret-456",
    }
    cfg = VapidConfig(
        public_key="vapid-pub",
        private_key="vapid-priv",
        subject="mailto:admin@eduevent.test",
    )
    with patch("notification.vapid.webpush") as mock_webpush:
        ok = send_web_push_notification(sub, '{"title":"Hi"}', vapid_config=cfg)
        assert ok is True
        mock_webpush.assert_called_once_with(
            subscription_info={
                "endpoint": "https://fcm.googleapis.com/fcm/send/dev-1",
                "keys": {"p256dh": "pub-key-123", "auth": "auth-secret-456"},
            },
            data='{"title":"Hi"}',
            vapid_private_key="vapid-priv",
            vapid_claims={"sub": "mailto:admin@eduevent.test"},
        )


def test_vapid_sender_skips_when_unconfigured():
    sub = {"endpoint": "https://push/1", "p256dh": "p", "auth": "a"}
    cfg = VapidConfig(public_key="", private_key="", subject="")
    with patch("notification.vapid.webpush") as mock_webpush:
        assert send_web_push_notification(sub, "{}", vapid_config=cfg) is False
        mock_webpush.assert_not_called()


def test_vapid_sender_raises_expired_on_410():
    sub = {"endpoint": "https://push/gone", "p256dh": "p", "auth": "a"}
    cfg = VapidConfig(
        public_key="pub",
        private_key="priv",
        subject="mailto:admin@eduevent.test",
    )
    exc = WebPushException("Gone", response=SimpleNamespace(status_code=410))
    with patch("notification.vapid.webpush", side_effect=exc):
        with pytest.raises(SubscriptionExpiredError):
            send_web_push_notification(sub, "{}", vapid_config=cfg)
