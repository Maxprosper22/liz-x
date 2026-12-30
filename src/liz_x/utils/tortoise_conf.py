"""Postgres when the environment says so. SQLite otherwise, so a desk can boot."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[3]
SQLITE_PATH = ROOT / "data" / "lizx.sqlite"


def _postgres_url() -> str | None:
    url = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")
    if url:
        if url.startswith("postgresql://"):
            url = "postgres://" + url[len("postgresql://") :]
        return url
    host = os.getenv("DB_HOST")
    name = os.getenv("DATABASE") or os.getenv("DB_NAME")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    port = os.getenv("DB_PORT") or "5432"
    if host and name and user and password:
        return f"postgres://{user}:{password}@{host}:{port}/{name}"
    return None


def database_url() -> str:
    postgres = _postgres_url()
    if postgres:
        return postgres
    SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite://{SQLITE_PATH}"


def using_postgres() -> bool:
    return database_url().startswith("postgres")


TORTOISE_ORM = {
    "connections": {"default": database_url()},
    "apps": {
        "models": {
            "models": ["liz_x.models"],
            "default_connection": "default",
        }
    },
    "use_tz": True,
    "timezone": "UTC",
}
