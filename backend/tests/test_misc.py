import pytest

from app import create_app
from app.extensions import db
from app.utils import make_excerpt, reading_time_minutes


def test_rate_limit_returns_json_429(monkeypatch):
    from app.config import TestingConfig

    monkeypatch.setattr(TestingConfig, "RATELIMIT_ENABLED", True)
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    client = app.test_client()
    codes = [
        client.post("/api/auth/login", json={"identifier": "x", "password": "y"}).status_code
        for _ in range(12)
    ]
    assert 429 in codes
    res = client.post("/api/auth/login", json={"identifier": "x", "password": "y"})
    assert res.status_code == 429 and res.get_json()["error"]["code"] == "too_many_requests"
    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_production_requires_secrets(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")


def test_unknown_env_rejected():
    with pytest.raises(RuntimeError):
        create_app("staging")


def test_excerpt_helpers():
    assert make_excerpt("Short **text**") == "Short text"
    assert make_excerpt("[link](http://x.y) here") == "link here"
    assert make_excerpt("## What worked\n\n- Tram 28\n- Hills\n\n1. First") == "What worked. Tram 28 Hills First"
    assert reading_time_minutes("word " * 450) == 3
    assert reading_time_minutes("") == 1


def test_database_url_always_uses_psycopg2_driver():
    from app.config import normalize_database_url

    expected = "postgresql+psycopg2://u:p@host:5432/db"
    assert normalize_database_url("postgres://u:p@host:5432/db") == expected
    assert normalize_database_url("postgresql://u:p@host:5432/db") == expected
    # explicit drivers and non-Postgres URLs are left alone
    assert normalize_database_url("postgresql+psycopg://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalize_database_url("sqlite:///x.db") == "sqlite:///x.db"


def test_postgres_url_builds_an_engine_with_the_installed_driver():
    # Regression: SQLAlchemy 2.1 defaulted to psycopg 3 (not installed), so the app crashed on import.
    from sqlalchemy import create_engine

    from app.config import normalize_database_url

    engine = create_engine(normalize_database_url("postgresql://u:p@localhost:5432/db"))  # no connection is made
    assert engine.dialect.driver == "psycopg2"
