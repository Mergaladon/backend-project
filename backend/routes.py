import re

from flask import Blueprint, jsonify, request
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

    return {"id": user.id, "email": user.email}, 200
