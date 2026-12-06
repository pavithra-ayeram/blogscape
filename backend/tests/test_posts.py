from conftest import POST


def create(client, headers, **overrides):
    return client.post("/api/posts", json={**POST, **overrides}, headers=headers)


def test_create_requires_auth(client):
    res = client.post("/api/posts", json=POST)
    assert res.status_code == 401


def test_create_and_get_post(client, auth):
    headers, user = auth
    res = create(client, headers)
    assert res.status_code == 201
    post = res.get_json()
    assert post["author"]["username"] == "alice"
    assert post["content"] == POST["content"]
    assert post["created_at"].endswith("Z")

    got = client.get(f"/api/posts/{post['id']}")
    assert got.status_code == 200
    assert got.get_json()["title"] == "Hello world"


def test_create_validation(client, auth):
    headers, _ = auth
    res = create(client, headers, title="   ", content="", category="nope")
    assert res.status_code == 422
    assert set(res.get_json()["error"]["fields"]) == {"title", "content", "category"}


def test_title_too_long_is_rejected_not_500(client, auth):
    headers, _ = auth
    res = create(client, headers, title="x" * 101)
    assert res.status_code == 422
    assert "title" in res.get_json()["error"]["fields"]


def test_title_is_stripped(client, auth):
    headers, _ = auth
    res = create(client, headers, title="  padded  ")
    assert res.get_json()["title"] == "padded"


def test_html_is_stored_verbatim_for_the_frontend_to_escape(client, auth):
    headers, _ = auth
    res = create(client, headers, title="<script>alert(1)</script>")
    assert res.status_code == 201
    assert res.get_json()["title"] == "<script>alert(1)</script>"
    assert res.mimetype == "application/json"


def test_get_missing_post_is_json_404(client):
    res = client.get("/api/posts/999")
    assert res.status_code == 404
    assert res.get_json()["error"]["code"] == "not_found"


def test_unknown_route_is_json_404(client):
    res = client.get("/api/nope")
    assert res.status_code == 404
    assert res.is_json


def test_list_is_paginated_newest_first(client, auth):
    headers, _ = auth
    for i in range(5):
        create(client, headers, title=f"Post {i}")
    res = client.get("/api/posts?per_page=2&page=1").get_json()
    assert res["total"] == 5 and res["pages"] == 3
    assert [p["title"] for p in res["items"]] == ["Post 4", "Post 3"]
    last = client.get("/api/posts?per_page=2&page=3").get_json()
    assert [p["title"] for p in last["items"]] == ["Post 0"]
    assert "content" not in res["items"][0]  # list responses carry an excerpt only


def test_list_filters_by_category(client, auth):
    headers, _ = auth
    create(client, headers, title="A", category="travel")
    create(client, headers, title="B", category="food")
    res = client.get("/api/posts?category=travel").get_json()
    assert [p["title"] for p in res["items"]] == ["A"]


def test_list_rejects_unknown_category_and_bad_paging(client):
    assert client.get("/api/posts?category=cats").status_code == 400
    assert client.get("/api/posts?page=0").status_code == 400
    assert client.get("/api/posts?per_page=abc").status_code == 400
    assert client.get("/api/posts?per_page=500").status_code == 400


def test_search_matches_title_and_content_and_escapes_wildcards(client, auth):
    headers, _ = auth
    create(client, headers, title="Sourdough diary", content="flour and water")
    create(client, headers, title="Other", content="100% pure joy")
    assert client.get("/api/posts?q=sourdough").get_json()["total"] == 1
    assert client.get("/api/posts?q=WATER").get_json()["total"] == 1
    assert client.get("/api/posts?q=100%25").get_json()["total"] == 1
    assert client.get("/api/posts?q=%25").get_json()["total"] == 1  # a literal %, not "match everything"


def test_excerpt_is_plain_text_cut_at_a_word(client, auth):
    headers, _ = auth
    body = "## Heading\n\n" + ("word " * 100)
    create(client, headers, content=body)
    item = client.get("/api/posts").get_json()["items"][0]
    assert "#" not in item["excerpt"]
    assert item["excerpt"].endswith("\u2026")
    assert len(item["excerpt"]) <= 161


def test_update_own_post(client, auth):
    headers, _ = auth
    pid = create(client, headers).get_json()["id"]
    res = client.put(f"/api/posts/{pid}", json={**POST, "title": "Edited"}, headers=headers)
    assert res.status_code == 200
    assert res.get_json()["title"] == "Edited"


def test_cannot_edit_or_delete_someone_elses_post(client, auth, make_user):
    headers, _ = auth
    other, _ = make_user("mallory")
    pid = create(client, headers).get_json()["id"]
    assert client.put(f"/api/posts/{pid}", json=POST, headers=other).status_code == 403
    assert client.delete(f"/api/posts/{pid}", headers=other).status_code == 403
    assert client.get(f"/api/posts/{pid}").status_code == 200


def test_delete_requires_auth_then_works(client, auth):
    headers, _ = auth
    pid = create(client, headers).get_json()["id"]
    assert client.delete(f"/api/posts/{pid}").status_code == 401
    assert client.delete(f"/api/posts/{pid}", headers=headers).status_code == 204
    assert client.get(f"/api/posts/{pid}").status_code == 404


def test_categories_with_counts(client, auth):
    headers, _ = auth
    create(client, headers, category="books")
    create(client, headers, category="books")
    items = {c["slug"]: c for c in client.get("/api/categories").get_json()["items"]}
    assert items["books"]["count"] == 2
    assert items["personal"]["count"] == 0
    assert items["food"]["label"] == "Restaurant Reviews"


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200 and res.get_json() == {"status": "ok"}


def test_cors_allows_configured_origin_only(client):
    ok = client.get("/api/health", headers={"Origin": "http://localhost:8080"})
    assert ok.headers.get("Access-Control-Allow-Origin") == "http://localhost:8080"
    bad = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "Access-Control-Allow-Origin" not in bad.headers


def test_security_headers(client):
    res = client.get("/api/health")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
