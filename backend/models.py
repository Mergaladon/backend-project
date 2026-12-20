# backend/models.py
# Models for the Event-bookings API will live here.

from werkzeug.security import check_password_hash

from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=db.func.now(),
    )

    def check_password(self, candidate_password):
        try:
            return check_password_hash(self.password_hash, candidate_password)
        except ValueError:
            return False
