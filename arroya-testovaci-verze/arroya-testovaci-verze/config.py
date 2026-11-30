import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # This distribution is intentionally locked to test mode.
    TEST_MODE = True
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

    # hlavní databáze
    SQLALCHEMY_DATABASE_URI = "sqlite:///catalog.db"
    SQLALCHEMY_BINDS = {
        "admin": "sqlite:///admin.db",
        "orders": "sqlite:///orders.db",
        "content": "sqlite:///content.db"
    }

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"

    JSON_AS_ASCII = False

    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
