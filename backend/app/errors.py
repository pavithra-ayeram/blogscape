"""Consistent JSON error responses for the whole API."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from .extensions import jwt

log = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields


def error_response(status, code, message, fields=None):
    body = {"error": {"code": code, "message": message}}
    if fields:
        body["error"]["fields"] = fields
    return jsonify(body), status


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return error_response(err.status, err.code, err.message, err.fields)

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        code = (err.name or "error").lower().replace(" ", "_")
        message = {
            404: "That resource doesn't exist.",
            405: "That method isn't allowed here.",
            413: "The request body is too large.",
            429: "Too many requests. Please slow down and try again shortly.",
        }.get(err.code, err.description)
        return error_response(err.code or 500, code, message)

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        log.exception("Unhandled error: %s", err)
        return error_response(500, "internal_server_error", "Something went wrong on our side.")

    @jwt.unauthorized_loader
    def missing_token(reason):
        return error_response(401, "unauthorized", "Sign in to do that.")

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return error_response(401, "invalid_token", "Your session is invalid. Please sign in again.")

    @jwt.expired_token_loader
    def expired_token(header, payload):
        return error_response(401, "token_expired", "Your session expired. Please sign in again.")
