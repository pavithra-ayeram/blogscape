"""Input validation. Each function returns cleaned data or raises ApiError(422)."""
import re

from flask import request

from .errors import ApiError
from .models import CATEGORIES

USERNAME_RE = re.compile(r"^[a-z0-9_]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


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


def validate_registration(data):
    username = _text(data, "username").lower()
    email = _text(data, "email").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""
    fields = {}
    if not USERNAME_RE.match(username):
        fields["username"] = "Use 3\u201330 letters, numbers or underscores."
    if len(email) > 120 or not EMAIL_RE.match(email):
        fields["email"] = "Enter a valid email address."
    if not 8 <= len(password) <= 128:
        fields["password"] = "Use 8\u2013128 characters."
    _fail(fields)
    return {"username": username, "email": email, "password": password}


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
