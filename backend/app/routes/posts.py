from flask import jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy.orm import joinedload

from ..errors import ApiError
from ..extensions import db, limiter
from ..models import CATEGORIES, Post, Recommendation, User
from ..utils import escape_like
from ..validators import json_body, positive_int_arg, validate_post
from . import api
from .auth import current_user, optional_user_id


def _get_post_or_404(post_id):
    post = db.session.get(Post, post_id, options=[joinedload(Post.author)])
    if post is None:
        raise ApiError(404, "not_found", "That post doesn't exist.")
    return post


def _require_owner(post, user):
    if post.author_id != user.id:
        raise ApiError(403, "forbidden", "You can only change your own posts.")


@api.get("/posts")
def list_posts():
    page = positive_int_arg("page", 1)
    per_page = positive_int_arg("per_page", 9, maximum=50)
    category = (request.args.get("category") or "").strip().lower()
    q = (request.args.get("q") or "").strip()
    author = (request.args.get("author") or "").strip().lower()
    recommended_by = (request.args.get("recommended_by") or "").strip().lower()

    stmt = db.select(Post).options(joinedload(Post.author))
    if category:
        if category not in CATEGORIES:
            raise ApiError(400, "invalid_parameter", "Unknown category.")
        stmt = stmt.where(Post.category == category)
    if author:
        stmt = stmt.where(Post.author.has(User.username == author))
    if q:
        pattern = f"%{escape_like(q[:100])}%"
        stmt = stmt.where(Post.title.ilike(pattern, escape="\\") | Post.content.ilike(pattern, escape="\\"))

    if recommended_by:
        # Posts this person recommends, most recently recommended first.
        stmt = (
            stmt.join(Recommendation, Recommendation.post_id == Post.id)
            .join(User, User.id == Recommendation.user_id)
            .where(User.username == recommended_by)
            .order_by(Recommendation.created_at.desc(), Post.id.desc())
        )
    else:
        stmt = stmt.order_by(Post.created_at.desc(), Post.id.desc())

    result = db.paginate(stmt, page=page, per_page=per_page, error_out=False)
    return jsonify(
        {
            "items": [post.to_dict() for post in result.items],
            "page": result.page,
            "per_page": result.per_page,
            "total": result.total,
            "pages": result.pages,
        }
    )


@api.get("/posts/<int:post_id>")
def get_post(post_id):
    post = _get_post_or_404(post_id)
    viewer = optional_user_id()
    mine = viewer is not None and db.session.get(Recommendation, (viewer, post.id)) is not None
    return jsonify(post.to_dict(full=True, recommended_by_me=mine))


@api.post("/posts")
@jwt_required()
@limiter.limit("30 per hour")
def create_post():
    user = current_user()
    data = validate_post(json_body())
    post = Post(author=user, **data)
    db.session.add(post)
    db.session.commit()
    return jsonify(post.to_dict(full=True)), 201


@api.put("/posts/<int:post_id>")
@jwt_required()
def update_post(post_id):
    user = current_user()
    post = _get_post_or_404(post_id)
    _require_owner(post, user)
    data = validate_post(json_body())
    for key, value in data.items():
        setattr(post, key, value)
    db.session.commit()
    mine = db.session.get(Recommendation, (user.id, post.id)) is not None
    return jsonify(post.to_dict(full=True, recommended_by_me=mine))


@api.delete("/posts/<int:post_id>")
@jwt_required()
def delete_post(post_id):
    user = current_user()
    post = _get_post_or_404(post_id)
    _require_owner(post, user)
    db.session.delete(post)
    db.session.commit()
    return "", 204


@api.post("/posts/<int:post_id>/recommend")
@jwt_required()
@limiter.limit("120 per hour")
def recommend_post(post_id):
    user = current_user()
    post = _get_post_or_404(post_id)
    if post.author_id == user.id:
        raise ApiError(403, "forbidden", "You can't recommend your own post.")
    if db.session.get(Recommendation, (user.id, post.id)) is None:  # idempotent
        db.session.add(Recommendation(user_id=user.id, post_id=post.id))
        db.session.commit()
    return jsonify({"recommended": True, "recommend_count": post.recommend_count})


@api.delete("/posts/<int:post_id>/recommend")
@jwt_required()
@limiter.limit("120 per hour")
def unrecommend_post(post_id):
    user = current_user()
    post = _get_post_or_404(post_id)
    existing = db.session.get(Recommendation, (user.id, post.id))
    if existing is not None:  # idempotent
        db.session.delete(existing)
        db.session.commit()
    return jsonify({"recommended": False, "recommend_count": post.recommend_count})
