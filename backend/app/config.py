"""Configuration, driven entirely by environment variables."""
import os
from datetime import timedelta

DEV_CORS_ORIGINS = [
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
]


def _database_url(default):
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return default
    return normalize_database_url(url)


def normalize_database_url(url):
    """Always use the psycopg2 driver for Postgres.

    Providers hand out "postgres://" or "postgresql://" with no driver. SQLAlchemy 2.1 would then
    pick psycopg 3 (not installed here) while older versions pick psycopg2, so name it explicitly.
    """
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url


def _split_csv(value):
    return [item.strip() for item in value.split(",") if item.strip()]


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    MAX_CONTENT_LENGTH = 256 * 1024  # enough for a post or a small avatar upload
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.environ.get("JWT_EXPIRES_HOURS", "24")))
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_DEFAULT = "300 per hour"
    RATELIMIT_HEADERS_ENABLED = True
    PROXY_FIX = False


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-change-me-0123456789abcdef")
    SQLALCHEMY_DATABASE_URI = _database_url("sqlite:///blogscape.db")
    CORS_ORIGINS = _split_csv(os.environ.get("CORS_ORIGINS", "")) or DEV_CORS_ORIGINS


class ProductionConfig(BaseConfig):
    DEBUG = False
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = _database_url(None)
    CORS_ORIGINS = _split_csv(os.environ.get("CORS_ORIGINS", ""))
    PROXY_FIX = True  # running behind a reverse proxy (Render, etc.)

    @classmethod
    def validate(cls):
        missing = [name for name in ("SECRET_KEY", "DATABASE_URL") if not os.environ.get(name)]
        if missing:
            raise RuntimeError(
                "Missing required environment variables for production: " + ", ".join(missing)
            )


class TestingConfig(BaseConfig):
    TESTING = True
    SECRET_KEY = "test-secret-key-that-is-long-enough-for-hmac-sha256"
    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:"))
    SQLALCHEMY_ENGINE_OPTIONS = {}
    RATELIMIT_ENABLED = False
    CORS_ORIGINS = ["http://localhost:8080"]


CONFIGS = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
