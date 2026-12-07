from flask import Blueprint

api = Blueprint("api", __name__, url_prefix="/api")

from . import auth, meta, posts, users  # noqa: E402,F401  (register routes on the blueprint)
