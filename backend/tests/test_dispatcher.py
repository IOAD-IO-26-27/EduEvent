import pytest

from notification.services.dispatcher_service import DispatcherService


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


def test_email_only_for_opted_in_users(dispatcher, repo, mail):
    repo.settings[1] = True
    dispatcher.handle_event_trigger(1, "registered", [1, 2])
    assert len(mail.sent) == 1
    assert mail.sent[0]["user_ids"] == [1]


def test_no_email_when_nobody_opted_in(dispatcher, mail):
    dispatcher.handle_event_trigger(1, "registered", [1, 2])
    assert mail.sent == []


def test_webhook_always_delegated(dispatcher, webhook):
    dispatcher.handle_event_trigger(7, "canceled", [])
    assert webhook.calls[0][0] == "canceled"
    assert webhook.calls[0][1]["eventId"] == 7


def test_db_error_rolls_back(dispatcher, repo):
    repo.fail = True
    with pytest.raises(RuntimeError):
        dispatcher.handle_event_trigger(1, "registered", [1])
    assert repo.rollbacks == 1


@pytest.mark.xfail(reason="Web Push (VAPID) nie jest zaimplementowany", strict=True)
def test_web_push_is_sent(dispatcher, repo):
    sent = []
    dispatcher.push_sender = lambda sub, payload: sent.append(sub)  # type: ignore[attr-defined]
    repo.subscriptions["https://push/1"] = {
        "user_id": 1,
        "auth": "a",
        "p256dh": "b",
    }
    dispatcher.handle_event_trigger(1, "registered", [1])
    assert sent
