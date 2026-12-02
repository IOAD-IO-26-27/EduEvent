from sqlalchemy import Boolean, Integer, Text
from sqlalchemy.orm import configure_mappers

from notification.models import (
    Notification,
    PushSubscription,
    UserNotification,
    UserSettings,
)


def _cols(model):
    return model.__table__.columns


def test_mappers_configure():
    configure_mappers()


def test_notifications_table():
    c = _cols(Notification)
    assert Notification.__tablename__ == "notifications"
    assert [k.name for k in Notification.__table__.primary_key] == ["id"]
    assert c.title.nullable is False
    assert c.detail.nullable is True
    assert c.timestamp.nullable is False
    assert c.timestamp.server_default is not None
    assert isinstance(c.id.type, Integer)


def test_user_notifications_table():
    c = _cols(UserNotification)
    pk = [k.name for k in UserNotification.__table__.primary_key]
    assert pk == ["notification_id", "user_id"]
    assert isinstance(c.read.type, Boolean)
    assert c.read.nullable is False
    assert "FALSE" in str(c.read.server_default.arg).upper()


def test_user_settings_default_false():
    c = _cols(UserSettings)
    assert [k.name for k in UserSettings.__table__.primary_key] == ["user_id"]
    assert c.email_notifications.nullable is False
    assert "FALSE" in str(c.email_notifications.server_default.arg).upper()
    assert UserSettings(user_id=1).email_notifications in (None, False)


def test_push_subscription_pk_is_endpoint():
    c = _cols(PushSubscription)
    assert [k.name for k in PushSubscription.__table__.primary_key] == [
        "endpoint"
    ]
    assert isinstance(c.endpoint.type, Text)
    assert c.endpoint.nullable is False
    assert c.auth.nullable is False
    assert c.p256dh.nullable is False
    assert c.user_id.nullable is False
    # user_id nie jest unikalny: wiele urządzeń na użytkownika
    assert not c.user_id.unique and not c.user_id.primary_key


def test_foreign_keys_and_cascade():
    for model, col in [
        (UserNotification, "user_id"),
        (UserSettings, "user_id"),
        (PushSubscription, "user_id"),
    ]:
        fk = next(iter(_cols(model)[col].foreign_keys))
        assert fk.target_fullname == "users.id"
        assert fk.ondelete == "CASCADE"
    fk = next(iter(_cols(UserNotification).notification_id.foreign_keys))
    assert fk.target_fullname == "notifications.id"
    assert fk.ondelete == "CASCADE"
