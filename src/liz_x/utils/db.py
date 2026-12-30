"""Kept for the original connection helper. The app uses Tortoise via tortoise_conf."""

from liz_x.utils.tortoise_conf import database_url, using_postgres

__all__ = ["database_url", "using_postgres"]
