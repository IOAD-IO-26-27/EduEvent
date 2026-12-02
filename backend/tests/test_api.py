import pytest

PUSH = "/user/notifications/push"
SUB = {"endpoint": "https://push/1", "keys": {"auth": "a", "p256dh": "b"}}


# --- autoryzacja ---------------------------------------------------------


@pytest.mark.parametrize(
    "method,url",
    [
        ("get", "/user/notifications"),
        ("patch", "/user/notifications"),
        ("get", "/user/settings"),
        ("patch", "/user/settings"),
        ("post", PUSH),
        ("patch", PUSH),
        ("delete", PUSH),
    ],
)
def test_requires_bearer_token(anon_client, method, url):
    assert getattr(anon_client, method)(url).status_code == 401


def test_bearer_without_provider_returns_401(anon_client):
    r = anon_client.get(
        "/user/settings", headers={"Authorization": "Bearer x"}
    )
    assert r.status_code == 401


# --- GET /user/notifications --------------------------------------------


def test_get_notifications_empty(client):
    r = client.get("/user/notifications")
    assert r.status_code == 200
    body = r.json()
    assert body["data"] == []
    assert body["pagination"]["totalItems"] == 0


def test_get_notifications_returns_page(client, repo):
    for i in range(3):
        repo.add_notification(1, f"n{i}")
    repo.add_notification(2, "cudze")

    body = client.get("/user/notifications?page=1&size=2").json()

    assert len(body["data"]) == 2
    assert body["data"][0]["title"] == "n2"
    assert isinstance(body["data"][0]["timestamp"], int)
    assert body["data"][0]["read"] is False
    p = body["pagination"]
    assert (p["totalItems"], p["totalPages"], p["hasNext"]) == (3, 2, True)


def test_get_notifications_size_limit(client):
    assert client.get("/user/notifications?size=101").status_code == 422
    assert client.get("/user/notifications?size=0").status_code == 422
    assert client.get("/user/notifications?page=0").status_code == 422


# --- PATCH /user/notifications ------------------------------------------


def test_mark_multiple_read(client, repo):
    a = repo.add_notification(1, "a")
    b = repo.add_notification(1, "b")
    r = client.patch(
        "/user/notifications",
        json=[
            {"notificationId": a, "read": True},
            {"notificationId": b, "read": True},
        ],
    )
    assert r.status_code == 200
    assert repo.user_notifications[(a, 1)] and repo.user_notifications[(b, 1)]
    assert repo.commits == 1 and repo.rollbacks == 0


def test_mark_read_db_error_rolls_back(client, repo):
    a = repo.add_notification(1, "a")
    repo.fail = True
    r = client.patch(
        "/user/notifications", json=[{"notificationId": a, "read": True}]
    )
    assert r.status_code == 500
    assert repo.rollbacks == 1 and repo.commits == 0


# --- /user/settings -----------------------------------------------------


def test_settings_default_false(client):
    r = client.get("/user/settings")
    assert r.status_code == 200
    assert r.json() == {"emailNotifications": False}


def test_settings_update(client, repo):
    assert (
        client.patch(
            "/user/settings", json={"emailNotifications": True}
        ).status_code
        == 200
    )
    assert client.get("/user/settings").json() == {"emailNotifications": True}
    assert repo.commits == 1


def test_settings_db_error_rolls_back(client, repo):
    repo.fail = True
    r = client.patch("/user/settings", json={"emailNotifications": True})
    assert r.status_code == 500
    assert repo.rollbacks == 1


# --- push ---------------------------------------------------------------


def test_register_push(client, repo):
    r = client.post(PUSH, json=SUB)
    assert r.status_code == 201
    assert repo.subscriptions["https://push/1"]["user_id"] == 1
    assert repo.commits == 1


def test_register_push_is_upsert(client, repo):
    client.post(PUSH, json=SUB)
    client.post(
        PUSH, json={**SUB, "keys": {"auth": "x", "p256dh": "y"}}
    )
    assert len(repo.subscriptions) == 1
    assert repo.subscriptions["https://push/1"]["auth"] == "x"


def test_register_push_multiple_devices(client, repo):
    client.post(PUSH, json=SUB)
    client.post(PUSH, json={**SUB, "endpoint": "https://push/2"})
    assert len(repo.subscriptions) == 2


def test_register_push_db_error_rolls_back(client, repo):
    repo.fail = True
    assert client.post(PUSH, json=SUB).status_code == 500
    assert repo.rollbacks == 1 and repo.commits == 0


def test_update_push(client, repo):
    client.post(PUSH, json=SUB)
    r = client.patch(
        PUSH,
        json={
            "oldEndpoint": "https://push/1",
            "subscription": {**SUB, "endpoint": "https://push/new"},
        },
    )
    assert r.status_code == 200
    assert list(repo.subscriptions) == ["https://push/new"]


def test_delete_push(client, repo):
    client.post(PUSH, json=SUB)
    r = client.request("DELETE", PUSH, json="https://push/1")
    assert r.status_code == 200
    assert repo.subscriptions == {}


# --- walidacja schematów Pydantic ---------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        {"endpoint": "x"},
        {"keys": {"auth": "a", "p256dh": "b"}},
        {"endpoint": "x", "keys": {"auth": "a"}},
        {"endpoint": "", "keys": {"auth": "a", "p256dh": "b"}},
        "nie-obiekt",
    ],
)
def test_register_push_invalid_body_is_422(client, repo, body):
    assert client.post(PUSH, json=body).status_code == 422
    assert repo.subscriptions == {} and repo.commits == 0


def test_update_push_invalid_body_is_422(client):
    assert client.patch(PUSH, json={"oldEndpoint": "x"}).status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        [{"notificationId": "abc", "read": True}],
        [{"read": True}],
        [{"notificationId": 1}],
        {"notificationId": 1, "read": True},
    ],
)
def test_mark_read_invalid_body_is_422(client, repo, body):
    assert client.patch("/user/notifications", json=body).status_code == 422
    assert repo.commits == 0


def test_settings_invalid_type_is_422(client):
    r = client.patch("/user/settings", json={"emailNotifications": "kto wie"})
    assert r.status_code == 422


def test_response_matches_openapi_shape(client, repo):
    repo.add_notification(1, "a")
    item = client.get("/user/notifications").json()["data"][0]
    assert set(item) == {"id", "title", "description", "timestamp", "read"}
    assert set(client.get("/user/notifications").json()["pagination"]) == {
        "page",
        "size",
        "totalItems",
        "totalPages",
        "hasNext",
        "hasPrevious",
    }


# --- znane luki (xfail: pokazują, co jeszcze trzeba naprawić) -----------


@pytest.mark.xfail(
    reason="Upsert nadpisuje user_id: możliwe przejęcie cudzej subskrypcji",
    strict=True,
)
def test_cannot_hijack_other_users_subscription(client, repo):
    repo.subscriptions["https://push/1"] = {
        "user_id": 2,
        "auth": "a",
        "p256dh": "b",
    }
    client.post(PUSH, json=SUB)
    assert repo.subscriptions["https://push/1"]["user_id"] == 2
