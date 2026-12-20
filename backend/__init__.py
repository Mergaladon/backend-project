import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from extensions import db, migrate

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from .config import CONFIGS

from .routes import main_bp

from .api_errors import register_error_handlers


def create_app(config_name):
    app = Flask(__name__)
    app.config.from_object(CONFIGS[config_name])

    # Make sure models (like User) are registered with SQLAlchemy
    from . import models

    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(main_bp)

    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "")
    app.config["JWT_ACCESS_TOKEN_SECONDS"] = int(
        os.getenv("JWT_ACCESS_TOKEN_SECONDS", "60")
    )
    if app.config["JWT_ACCESS_TOKEN_SECONDS"] <= 0:
        raise ValueError("JWT_ACCESS_TOKEN_SECONDS must be greater than zero")

    register_error_handlers(app)
    return app
