import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, username="alice", email=None, password="password123"):
    return client.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email or f"{username}@example.com",
            "password": password,
            "display_name": username.title(),
        },
    )


@pytest.fixture()
def auth(client):
    """Register a user and return (headers, user_dict)."""
    res = register(client)
    body = res.get_json()
    return {"Authorization": f"Bearer {body['token']}"}, body["user"]


@pytest.fixture()
def make_user(client):
    def _make(username):
        body = register(client, username).get_json()
        return {"Authorization": f"Bearer {body['token']}"}, body["user"]

    return _make


POST = {"title": "Hello world", "content": "My **first** post.", "category": "personal"}

# A valid 1x1 PNG, as a data URL (what the frontend sends after resizing).
PNG_DATA_URL = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)
