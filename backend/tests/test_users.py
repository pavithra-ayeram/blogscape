from conftest import PNG_DATA_URL, POST, register


def create(client, headers, **overrides):
    return client.post("/api/posts", json={**POST, **overrides}, headers=headers)


def test_register_with_avatar_and_serve_it(client):
    res = client.post(
        "/api/auth/register",
        json={"username": "erin", "email": "e@example.com", "password": "password123",
              "display_name": "Erin", "avatar": PNG_DATA_URL},
    )
    assert res.status_code == 201
    version = res.get_json()["user"]["avatar_version"]
    assert version
    img = client.get(f"/api/users/erin/avatar?v={version}")
    assert img.status_code == 200 and img.mimetype == "image/png"
    assert img.data.startswith(b"\x89PNG")
    assert "immutable" in img.headers["Cache-Control"]


def test_avatar_validation(client):
    base = {"username": "frank", "email": "f@example.com", "password": "password123", "display_name": "Frank"}
    bad = [
        "not a data url",
        "data:image/svg+xml;base64,PHN2Zy8+",
        "data:image/png;base64,!!!notbase64!!!",
        "data:image/png;base64,aGVsbG8gd29ybGQ=",  # valid base64, but not an image
        "data:image/png;base64," + "A" * 200_000,  # far too large
    ]
    for value in bad:
        res = client.post("/api/auth/register", json={**base, "avatar": value})
        assert res.status_code == 422, value[:40]
        assert "avatar" in res.get_json()["error"]["fields"]


def test_missing_avatar_is_404(client, auth):
    assert client.get("/api/users/alice/avatar").status_code == 404


def test_update_profile_and_avatar_lifecycle(client, auth):
    headers, _ = auth
    res = client.put("/api/users/me", headers=headers,
                     json={"display_name": "Alice A", "bio": "Writer", "location": "Paris", "avatar": PNG_DATA_URL})
    assert res.status_code == 200
    user = res.get_json()["user"]
    assert user["display_name"] == "Alice A" and user["avatar_version"]

    # omitting `avatar` keeps it
    res = client.put("/api/users/me", headers=headers, json={"display_name": "Alice B"})
    assert res.get_json()["user"]["avatar_version"] == user["avatar_version"]
    assert res.get_json()["user"]["bio"] is None  # blank fields are cleared

    # null removes it
    res = client.put("/api/users/me", headers=headers, json={"display_name": "Alice B", "avatar": None})
    assert res.get_json()["user"]["avatar_version"] is None
    assert client.get("/api/users/alice/avatar").status_code == 404


def test_update_profile_validation_and_auth(client, auth):
    headers, _ = auth
    assert client.put("/api/users/me", json={"display_name": "x"}).status_code == 401
    res = client.put("/api/users/me", headers=headers, json={"display_name": " ", "bio": "x" * 281})
    assert res.status_code == 422
    assert set(res.get_json()["error"]["fields"]) == {"display_name", "bio"}


def test_public_profile_has_stats(client, auth, make_user):
    headers, _ = auth
    other, _ = make_user("bob")
    pid = create(client, other, title="Bob's post").get_json()["id"]
    create(client, headers, title="One")
    create(client, headers, title="Two")
    client.post(f"/api/posts/{pid}/recommend", headers=headers)
    body = client.get("/api/users/ALICE").get_json()
    assert body["user"]["username"] == "alice"
    assert "email" not in body["user"]
    assert body["stats"] == {"posts": 2, "recommendations": 1}


def test_profile_of_unknown_user_is_404(client):
    res = client.get("/api/users/nobody")
    assert res.status_code == 404 and res.get_json()["error"]["code"] == "not_found"


def test_posts_can_be_filtered_by_author(client, auth, make_user):
    headers, _ = auth
    other, _ = make_user("bob")
    create(client, headers, title="Mine")
    create(client, other, title="Theirs")
    items = client.get("/api/posts?author=bob").get_json()["items"]
    assert [p["title"] for p in items] == ["Theirs"]
    assert items[0]["author"]["display_name"] == "Bob"
    assert client.get("/api/posts?author=ghost").get_json()["total"] == 0
