from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from extensions import db, migrate
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from .config import CONFIGS
from .config import CONFIGS
from .routes import main_bp


def create_app(config_name):
    app = Flask(__name__)
    app.config.from_object(CONFIGS[config_name])
    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(main_bp)    

    return app
