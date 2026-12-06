import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import CONFIGS
from .errors import register_error_handlers
from .extensions import cors, db, jwt, limiter, migrate


def create_app(env=None):
    load_dotenv()
    env = env or os.environ.get("APP_ENV", "development")
    if env not in CONFIGS:
        raise RuntimeError(f"Unknown APP_ENV '{env}'. Use one of: {', '.join(CONFIGS)}")
    config = CONFIGS[env]
    if hasattr(config, "validate"):
        config.validate()

    app = Flask(__name__, static_folder=None)
    app.config.from_object(config)

    logging.basicConfig(
        level=logging.DEBUG if app.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if app.config["PROXY_FIX"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    migrate.init_app(app, db, directory=str(Path(__file__).resolve().parent.parent / "migrations"))
    jwt.init_app(app)
    limiter.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        max_age=600,
    )

    from .routes import api

    app.register_blueprint(api)
    register_error_handlers(app)

    from .cli import register_cli

    register_cli(app)

    @app.get("/")
    def index():
        return jsonify({"name": "BlogScape API", "docs": "/api/health", "version": "1.0.0"})

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response

    return app
