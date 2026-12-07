from conftest import POST


def create(client, headers, **overrides):
    return client.post("/api/posts", json={**POST, **overrides}, headers=headers).get_json()["id"]


def test_recommend_requires_auth(client, auth, make_user):
    headers, _ = auth
    pid = create(client, headers)
    assert client.post(f"/api/posts/{pid}/recommend").status_code == 401
    assert client.delete(f"/api/posts/{pid}/recommend").status_code == 401


def test_recommend_and_unrecommend_another_authors_post(client, auth, make_user):
    headers, _ = auth
    reader, _ = make_user("reader")
    pid = create(client, headers)

    res = client.post(f"/api/posts/{pid}/recommend", headers=reader)
    assert res.status_code == 200
    assert res.get_json() == {"recommended": True, "recommend_count": 1}

    # idempotent: recommending twice still counts once
    assert client.post(f"/api/posts/{pid}/recommend", headers=reader).get_json()["recommend_count"] == 1

    res = client.delete(f"/api/posts/{pid}/recommend", headers=reader)
    assert res.get_json() == {"recommended": False, "recommend_count": 0}
    assert client.delete(f"/api/posts/{pid}/recommend", headers=reader).get_json()["recommend_count"] == 0


def test_cannot_recommend_own_post(client, auth):
    headers, _ = auth
    pid = create(client, headers)
    res = client.post(f"/api/posts/{pid}/recommend", headers=headers)
    assert res.status_code == 403 and res.get_json()["error"]["code"] == "forbidden"


def test_recommend_missing_post_is_404(client, auth):
    headers, _ = auth
    assert client.post("/api/posts/999/recommend", headers=headers).status_code == 404


def test_post_detail_reports_count_and_whether_viewer_recommended(client, auth, make_user):
    headers, _ = auth
    reader, _ = make_user("reader")
    other, _ = make_user("other")
    pid = create(client, headers)
    client.post(f"/api/posts/{pid}/recommend", headers=reader)
    client.post(f"/api/posts/{pid}/recommend", headers=other)

    anon = client.get(f"/api/posts/{pid}").get_json()
    assert anon["recommend_count"] == 2 and anon["recommended_by_me"] is False
    assert client.get(f"/api/posts/{pid}", headers=reader).get_json()["recommended_by_me"] is True
    assert client.get(f"/api/posts/{pid}", headers=headers).get_json()["recommended_by_me"] is False


def test_bad_token_on_public_post_is_treated_as_anonymous(client, auth):
    headers, _ = auth
    pid = create(client, headers)
    res = client.get(f"/api/posts/{pid}", headers={"Authorization": "Bearer garbage.token.here"})
    assert res.status_code == 200 and res.get_json()["recommended_by_me"] is False


def test_list_includes_recommend_count(client, auth, make_user):
    headers, _ = auth
    reader, _ = make_user("reader")
    pid = create(client, headers)
    client.post(f"/api/posts/{pid}/recommend", headers=reader)
    assert client.get("/api/posts").get_json()["items"][0]["recommend_count"] == 1


def test_recommended_by_filter_lists_other_authors_posts_newest_recommendation_first(client, auth, make_user):
    headers, _ = auth
    reader, _ = make_user("reader")
    first, second, third = (create(client, headers, title=t) for t in ("First", "Second", "Third"))
    for pid in (first, third, second):  # recommended in this order
        client.post(f"/api/posts/{pid}/recommend", headers=reader)

    body = client.get("/api/posts?recommended_by=reader").get_json()
    assert [p["title"] for p in body["items"]] == ["Second", "Third", "First"]
    assert body["total"] == 3
    assert client.get("/api/posts?recommended_by=alice").get_json()["total"] == 0  # alice recommended nothing
    assert client.get("/api/posts?recommended_by=ghost").get_json()["total"] == 0


def test_recommended_by_combines_with_category(client, auth, make_user):
    headers, _ = auth
    reader, _ = make_user("reader")
    food = create(client, headers, title="Food", category="food")
    book = create(client, headers, title="Book", category="books")
    for pid in (food, book):
        client.post(f"/api/posts/{pid}/recommend", headers=reader)
    items = client.get("/api/posts?recommended_by=reader&category=books").get_json()["items"]
    assert [p["title"] for p in items] == ["Book"]


def test_deleting_a_post_removes_its_recommendations(client, auth, make_user):
    headers, _ = auth
    reader, _ = make_user("reader")
    pid = create(client, headers)
    client.post(f"/api/posts/{pid}/recommend", headers=reader)
    client.delete(f"/api/posts/{pid}", headers=headers)
    assert client.get("/api/users/reader").get_json()["stats"]["recommendations"] == 0
    assert client.get("/api/posts?recommended_by=reader").get_json()["total"] == 0
