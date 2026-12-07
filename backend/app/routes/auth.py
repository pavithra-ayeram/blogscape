from flask import jsonify
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required, verify_jwt_in_request
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt import PyJWTError
from sqlalchemy import or_

from ..errors import ApiError
from ..extensions import db, limiter
from ..models import User, set_avatar
from ..validators import json_body, validate_login, validate_registration
from . import api


def current_user():
    """The signed-in user for a @jwt_required route (401 if the account no longer exists)."""
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        raise ApiError(401, "invalid_token", "Your session is invalid. Please sign in again.")
    return user


def optional_user_id():
    """The signed-in user's id, or None. A missing, invalid or expired token just means 'anonymous'."""
    try:
        verify_jwt_in_request(optional=True)
    except (JWTExtendedException, PyJWTError):
        return None
    identity = get_jwt_identity()
    return int(identity) if identity else None


def _session_payload(user, status=200):
    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict(private=True)}), status


@api.post("/auth/register")
@limiter.limit("5 per minute; 30 per hour")
def register():
    data = validate_registration(json_body())
    fields = {}
    if User.query.filter_by(username=data["username"]).first():
        fields["username"] = "That username is taken."
    if User.query.filter_by(email=data["email"]).first():
        fields["email"] = "An account with that email already exists."
    if fields:
        raise ApiError(409, "conflict", "Please fix the highlighted fields.", fields)

    user = User(
        username=data["username"],
        email=data["email"],
        display_name=data["display_name"],
        bio=data["bio"],
        location=data["location"],
    )
    user.set_password(data["password"])
    set_avatar(user, data["avatar"])
    db.session.add(user)
    db.session.commit()
    return _session_payload(user, 201)


@api.post("/auth/login")
@limiter.limit("10 per minute; 100 per hour")
def login():
    data = validate_login(json_body())
    ident = data["identifier"]
    user = User.query.filter(or_(User.username == ident, User.email == ident)).first()
    if user is None or not user.check_password(data["password"]):
        raise ApiError(401, "invalid_credentials", "Wrong username/email or password.")
    return _session_payload(user)


@api.get("/auth/me")
@jwt_required()
def me():
    return jsonify({"user": current_user().to_dict(private=True)})
