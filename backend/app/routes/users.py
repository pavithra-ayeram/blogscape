from flask import Response, jsonify, request
from flask_jwt_extended import jwt_required
from sqlalchemy import func

from ..errors import ApiError
from ..extensions import db, limiter
from ..models import Post, Recommendation, User, set_avatar
from ..validators import json_body, validate_profile_update
from . import api
from .auth import current_user


def _user_or_404(username):
    user = User.query.filter_by(username=username.lower()).first()
    if user is None:
        raise ApiError(404, "not_found", "That profile doesn't exist.")
    return user


@api.get("/users/<username>")
def get_profile(username):
    user = _user_or_404(username)
    posts = db.session.scalar(db.select(func.count(Post.id)).where(Post.author_id == user.id))
    recommended = db.session.scalar(db.select(func.count()).select_from(Recommendation).where(Recommendation.user_id == user.id))
    return jsonify({"user": user.to_dict(), "stats": {"posts": posts, "recommendations": recommended}})


@api.get("/users/<username>/avatar")
def get_avatar(username):
    user = _user_or_404(username)
    if not user.avatar_data:
        raise ApiError(404, "not_found", "No profile picture.")
    response = Response(user.avatar_data, mimetype=user.avatar_mime)
    # The ?v= hash changes whenever the picture does, so a long cache is safe when it matches.
    versioned = request.args.get("v") == user.avatar_version
    response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if versioned else "public, max-age=300"
    return response


@api.put("/users/me")
@jwt_required()
@limiter.limit("20 per hour")
def update_me():
    user = current_user()
    data = validate_profile_update(json_body())
    user.display_name = data["display_name"]
    user.bio = data["bio"]
    user.location = data["location"]
    if "avatar" in data:
        set_avatar(user, data["avatar"])
    db.session.commit()
    return jsonify({"user": user.to_dict(private=True)})
