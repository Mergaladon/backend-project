import re

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request
from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from extensions import db
from .models import User

from datetime import datetime as _EventDateTime, timezone as _event_timezone
from .models import Event as _OwnedEvent

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    return "Hello, world!"


@main_bp.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


@main_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        data = {}

    email = data.get("email")
    password = data.get("password")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (email, password)
    ):
        return {
            "code": "validation_error",
            "message": "Email and password are required",
        }, 400

    email = email.strip()

    if not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email):
        return {
            "code": "validation_error",
            "message": "Invalid email format",
        }, 400

    if len(password) < 8:
        return {
            "code": "validation_error",
            "message": "Password must be at least 8 characters",
        }, 400

    user = User(email=email, password_hash=generate_password_hash(password))
    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if User.query.filter_by(email=email).first() is not None:
            return {
                "code": "validation_error",
                "message": "Email already in use",
            }, 409
        raise

    return {
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat(),
    }, 201


@main_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}

    email = data.get("email")
    password = data.get("password")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (email, password)
    ):
        return {
            "code": "validation_error",
            "message": "Email and password are required",
        }, 400

    user = User.query.filter_by(email=email.strip()).first()
    if user is None or not user.check_password(password):
        return {
            "code": "invalid_credentials",
            "message": "Invalid email or password",
        }, 401

    secret = current_app.config["JWT_SECRET_KEY"]
    if len(secret.encode("utf-8")) < 32:
        current_app.logger.error("JWT signing key is missing or too short")
        return {
            "code": "configuration_error",
            "message": "Login is temporarily unavailable",
        }, 503

    lifetime = current_app.config["JWT_ACCESS_TOKEN_SECONDS"]
    access_token = jwt.encode(
        {
            "sub": str(user.id),
            "role": "user",
            "exp": datetime.now(timezone.utc) + timedelta(seconds=lifetime),
        },
        secret,
        algorithm="HS256",
    )

    return {
        "id": user.id,
        "email": user.email,
        "access_token": access_token,
    }, 200

def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        header = request.headers.get("Authorization")
        if header is None:
            return jsonify(error="Missing Authorization header"), 401

        scheme, _, token = header.partition(" ")
        if scheme != "Bearer" or not token or any(c.isspace() for c in token):
            return jsonify(error="Malformed Authorization header"), 401

        try:
            claims = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )
            subject = claims["sub"]
            if not isinstance(subject, str) or not subject.isdecimal():
                return jsonify(error="Invalid or expired token"), 401
            user_id = int(subject)


        except jwt.ExpiredSignatureError:
            return jsonify(
                code="token_expired", message="Access token has expired"
            ), 401
        except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError):
            return jsonify(
                code="invalid_token", message="Invalid access token"
            ), 401

        g.current_user_id = user_id
        return view(*args, **kwargs)

    return wrapped

def _profile_json(user):
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@main_bp.get("/me")
@require_auth
def me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify(error="User not found"), 404

    return jsonify(_profile_json(user)), 200

@main_bp.patch("/me")
@require_auth
def update_me():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"name"}:
        return jsonify(
            code="validation_error",
            message="Send a JSON object with only the name field",
        ), 400

    name = data["name"]
    if name is not None:
        if not isinstance(name, str):
            return jsonify(
                code="validation_error",
                message="Name must be a string or null",
            ), 400

        name = name.strip()
        if not 1 <= len(name) <= 100:
            return jsonify(
                code="validation_error",
                message="Name must be between 1 and 100 characters",
            ), 400

    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify(error="User not found"), 404

    user.name = name
    db.session.commit()
    return jsonify(_profile_json(user)), 200


def me():
    user = db.session.get(User, g.current_user_id)
    if user is None:
        return jsonify(error="User not found"), 404

    return jsonify(_profile_json(user)), 200

def _event_json(event):
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "starts_at": _event_utc_isoformat(event.starts_at),
        "location": event.location,
        "created_at": _event_utc_isoformat(event.created_at),
        "user_id": event.user_id,
    }


def _event_utc_isoformat(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=_event_timezone.utc)
    return value.astimezone(_event_timezone.utc).isoformat()


def _event_validation_error(message):
    return jsonify(code="validation_error", message=message), 400


@main_bp.post("/events")
@require_auth
def create_owned_event():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _event_validation_error("Request body must be a JSON object.")
    if data.keys() - {"title", "description", "starts_at", "location"}:
        return _event_validation_error("Only title, description, starts_at, and location are accepted.")

    title = data.get("title")
    if not isinstance(title, str) or not (1 <= len(title.strip()) <= 150):
        return _event_validation_error("Title must be 1 to 150 characters.")
    location = data.get("location")
    if not isinstance(location, str) or not (1 <= len(location.strip()) <= 255):
        return _event_validation_error("Location must be 1 to 255 characters.")
    description = data.get("description")
    if description is not None and not isinstance(description, str):
        return _event_validation_error("Description must be a string or null.")

    raw_start = data.get("starts_at")
    if not isinstance(raw_start, str) or "T" not in raw_start:
        return _event_validation_error("starts_at must be an ISO 8601 datetime.")
    try:
        starts_at = _EventDateTime.fromisoformat(raw_start)
        if starts_at.tzinfo is not None:
            starts_at = starts_at.astimezone(_event_timezone.utc).replace(tzinfo=None)
    except (ValueError, OverflowError):
        return _event_validation_error("starts_at must be an ISO 8601 datetime.")

    event = _OwnedEvent(
        title=title.strip(),
        description=description,
        starts_at=starts_at,
        location=location.strip(),
        user_id=g.current_user_id,
    )
    db.session.add(event)
    db.session.commit()
    return jsonify(_event_json(event)), 201


@main_bp.get("/events")
@require_auth
def list_owned_events():
    events = _OwnedEvent.query.filter_by(user_id=g.current_user_id).all()
    return jsonify([_event_json(event) for event in events]), 200


@main_bp.get("/events/<int:event_id>")
@require_auth
def get_owned_event(event_id):
    # SQLite integer primary keys are signed 64-bit values.
    event = None
    if event_id <= 2**63 - 1:
        event = _OwnedEvent.query.filter_by(id=event_id, user_id=g.current_user_id).one_or_none()
    if event is None:
        return jsonify(code="not_found", message="Event not found"), 404
    return jsonify(_event_json(event)), 200


def _event_for_write(event_id):
    if event_id > 2**63 - 1:
        return None
    return _OwnedEvent.query.filter_by(id=event_id, user_id=g.current_user_id).one_or_none()


@main_bp.patch("/events/<int:event_id>")
@require_auth
def update_owned_event(event_id):
    event = _event_for_write(event_id)
    if event is None:
        return jsonify(code="not_found", message="Event not found"), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return _event_validation_error("Request body must be a nonempty JSON object.")
    if data.keys() - {"title", "description", "starts_at", "location"}:
        return _event_validation_error("Only title, description, starts_at, and location are accepted.")

    for field, limit in (("title", 150), ("location", 255)):
        if field in data:
            value = data[field]
            if not isinstance(value, str) or not (1 <= len(value.strip()) <= limit):
                return _event_validation_error(f"{field.capitalize()} must be 1 to {limit} characters.")
            data[field] = value.strip()

    description = data.get("description")
    if description is not None and not isinstance(description, str):
        return _event_validation_error("Description must be a string or null.")

    if "starts_at" in data:
        raw_start = data["starts_at"]
        if not isinstance(raw_start, str) or "T" not in raw_start:
            return _event_validation_error("starts_at must be an ISO 8601 datetime.")
        try:
            starts_at = _EventDateTime.fromisoformat(raw_start)
            if starts_at.tzinfo is not None:
                starts_at = starts_at.astimezone(_event_timezone.utc).replace(tzinfo=None)
        except (ValueError, OverflowError):
            return _event_validation_error("starts_at must be an ISO 8601 datetime.")
        data["starts_at"] = starts_at

    for field, value in data.items():
        setattr(event, field, value)
    db.session.commit()
    return jsonify(_event_json(event)), 200


@main_bp.delete("/events/<int:event_id>")
@require_auth
def delete_owned_event(event_id):
    event = _event_for_write(event_id)
    if event is None:
        return jsonify(code="not_found", message="Event not found"), 404
    db.session.delete(event)
    db.session.commit()
    return "", 204
