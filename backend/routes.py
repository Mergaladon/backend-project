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
