from flask import jsonify
from sqlalchemy import func, text

from ..extensions import db
from ..models import CATEGORIES, Post
from . import api


@api.get("/health")
def health():
    db.session.execute(text("SELECT 1"))
    return jsonify({"status": "ok"})


@api.get("/categories")
def categories():
    counts = dict(db.session.execute(db.select(Post.category, func.count(Post.id)).group_by(Post.category)).all())
    return jsonify(
        {"items": [{"slug": slug, "label": label, "count": counts.get(slug, 0)} for slug, label in CATEGORIES.items()]}
    )
