"""Input validation. Each function returns cleaned data or raises ApiError(422)."""
import base64
import binascii
import re

from flask import request

from .errors import ApiError
from .models import CATEGORIES

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RESERVED_USERNAMES = {"me", "admin", "root", "api", "null", "undefined", "support", "blogscape"}
AVATAR_PREFIXES = ("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")
MAX_AVATAR_BYTES = 120_000


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_json", "Send a JSON object in the request body.")
    return data


def _text(data, key):
    value = data.get(key)
    return value.strip() if isinstance(value, str) else ""


def _fail(fields):
    if fields:
        raise ApiError(422, "validation_error", "Please fix the highlighted fields.", fields)


def sniff_image(data):
    """Detect the real type from magic bytes (never trust the declared type)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _avatar(value, fields):
    """Decode a data-URL avatar. Returns (bytes, mime) or None, recording any problem in `fields`."""
    if not isinstance(value, str) or not value.startswith(AVATAR_PREFIXES):
        fields["avatar"] = "Upload a JPEG, PNG or WebP image."
        return None
    payload = value.split(",", 1)[1]
    if len(payload) > MAX_AVATAR_BYTES * 4 // 3 + 8:
        fields["avatar"] = "That image is too large. Use one under 120 KB."
        return None
    try:
        data = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        fields["avatar"] = "That image couldn't be read."
        return None
    mime = sniff_image(data)
    if mime is None or len(data) > MAX_AVATAR_BYTES:
        fields["avatar"] = "Upload a JPEG, PNG or WebP image under 120 KB."
        return None
    return data, mime


def _profile_fields(data, fields):
    display_name = _text(data, "display_name")
    bio = _text(data, "bio")
    location = _text(data, "location")
    if not display_name:
        fields["display_name"] = "Tell us what to call you."
    elif len(display_name) > 50:
        fields["display_name"] = "Keep your name to 50 characters or fewer."
    if len(bio) > 280:
        fields["bio"] = "Keep your bio to 280 characters or fewer."
    if len(location) > 60:
        fields["location"] = "Keep the location to 60 characters or fewer."
    return {"display_name": display_name, "bio": bio or None, "location": location or None}


def validate_registration(data):
    username = _text(data, "username").lower()
    email = _text(data, "email").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""
    fields = {}
    if not USERNAME_RE.match(username):
        fields["username"] = "Use 3\u201330 letters, numbers or underscores."
    elif username in RESERVED_USERNAMES:
        fields["username"] = "That username is reserved."
    if len(email) > 120 or not EMAIL_RE.match(email):
        fields["email"] = "Enter a valid email address."
    if not 8 <= len(password) <= 128:
        fields["password"] = "Use 8\u2013128 characters."
    profile = _profile_fields(data, fields)
    avatar = _avatar(data["avatar"], fields) if data.get("avatar") else None
    _fail(fields)
    return {"username": username, "email": email, "password": password, "avatar": avatar, **profile}


def validate_profile_update(data):
    """`avatar` omitted = keep, null = remove, data URL = replace."""
    fields = {}
    profile = _profile_fields(data, fields)
    result = dict(profile)
    if "avatar" in data:
        result["avatar"] = _avatar(data["avatar"], fields) if data["avatar"] is not None else None
    _fail(fields)
    return result


def validate_login(data):
    identifier = _text(data, "identifier").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""
    fields = {}
    if not identifier:
        fields["identifier"] = "Enter your username or email."
    if not password:
        fields["password"] = "Enter your password."
    _fail(fields)
    return {"identifier": identifier, "password": password}


def validate_post(data):
    title = _text(data, "title")
    content = _text(data, "content")
    category = _text(data, "category").lower()
    fields = {}
    if not title:
        fields["title"] = "Add a title."
    elif len(title) > 100:
        fields["title"] = "Keep the title to 100 characters or fewer."
    if not content:
        fields["content"] = "Write something before publishing."
    elif len(content) > 20000:
        fields["content"] = "Keep the post under 20,000 characters."
    if category not in CATEGORIES:
        fields["category"] = "Choose one of: " + ", ".join(CATEGORIES) + "."
    _fail(fields)
    return {"title": title, "content": content, "category": category}


def positive_int_arg(name, default, maximum=None):
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < 1 or (maximum is not None and value > maximum):
        limit = f" between 1 and {maximum}" if maximum else " of 1 or more"
        raise ApiError(400, "invalid_parameter", f"'{name}' must be a number{limit}.")
    return value
