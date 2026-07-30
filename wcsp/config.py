"""Application configuration for the Water Can Supply Management System."""

import os
from datetime import timedelta
from urllib.parse import quote_plus

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_local_env():
    """Load simple KEY=VALUE settings from a local .env file when present."""

    env_path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def database_uri():
    """Build the PostgreSQL connection string from environment settings."""

    if os.getenv("DATABASE_URL"):
        return os.getenv("DATABASE_URL")

    user = os.getenv("DB_USER", "postgres")
    password = quote_plus(os.getenv("DB_PASSWORD", "muthu123"))
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "water_can_management")
    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"


load_local_env()


class Config:
    """Base Flask configuration loaded by app.py."""

    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")
    SQLALCHEMY_DATABASE_URI = database_uri()
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT_SECONDS", "5"))},
        "pool_pre_ping": True,
    }
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_TYPE = "filesystem"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=int(os.getenv("SESSION_TIMEOUT_MINUTES", "45")))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    COMPANY_NAME = "RIYAN Pure Water Can Supply"
