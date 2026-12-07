from conftest import register


def test_register_returns_token_and_private_user(client):
    res = register(client)
    assert res.status_code == 201
    body = res.get_json()
    assert body["token"]
    assert body["user"]["username"] == "alice"
    assert body["user"]["email"] == "alice@example.com"
    assert "password" not in str(body)


def test_register_lowercases_username(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "Carol_1", "email": "Carol@Example.com", "password": "password123", "display_name": "Carol"},
    )
    assert res.status_code == 201
    assert res.get_json()["user"]["username"] == "carol_1"
    assert res.get_json()["user"]["email"] == "carol@example.com"


def test_register_validation_errors(client):
    res = client.post("/api/auth/register", json={"username": "a", "email": "nope", "password": "short"})
    assert res.status_code == 422
    fields = res.get_json()["error"]["fields"]
    assert set(fields) == {"username", "email", "password", "display_name"}


def test_register_stores_profile_details(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "dana", "email": "d@example.com", "password": "password123",
              "display_name": "  Dana K  ", "bio": "Hi there", "location": "Oslo"},
    )
    user = res.get_json()["user"]
    assert (user["display_name"], user["bio"], user["location"]) == ("Dana K", "Hi there", "Oslo")
    assert user["avatar_version"] is None


def test_register_rejects_reserved_username(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "admin", "email": "a@example.com", "password": "password123", "display_name": "A"},
    )
    assert res.status_code == 422 and "username" in res.get_json()["error"]["fields"]


def test_register_duplicates_conflict(client):
    register(client)
    res = register(client)
    assert res.status_code == 409
    assert set(res.get_json()["error"]["fields"]) == {"username", "email"}


def test_register_rejects_non_json(client):
    res = client.post("/api/auth/register", data="username=a", content_type="application/x-www-form-urlencoded")
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "invalid_json"


def test_login_with_username_and_email(client):
    register(client)
    for ident in ("alice", "ALICE@example.com"):
        res = client.post("/api/auth/login", json={"identifier": ident, "password": "password123"})
        assert res.status_code == 200, ident
        assert res.get_json()["token"]


def test_login_wrong_password(client):
    register(client)
    res = client.post("/api/auth/login", json={"identifier": "alice", "password": "wrongpass1"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "invalid_credentials"


def test_login_unknown_user_same_error(client):
    res = client.post("/api/auth/login", json={"identifier": "ghost", "password": "whatever123"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "invalid_credentials"


def test_me_requires_token(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "unauthorized"


def test_me_returns_user(client, auth):
    headers, user = auth
    res = client.get("/api/auth/me", headers=headers)
    assert res.status_code == 200
    assert res.get_json()["user"]["id"] == user["id"]


def test_me_rejects_garbage_token(client):
    res = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.token"})
    assert res.status_code == 401
    assert res.get_json()["error"]["code"] == "invalid_token"
