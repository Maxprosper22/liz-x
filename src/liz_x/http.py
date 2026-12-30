"""Small response helpers shared by the views."""

import os
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sanic.response import json

T = TypeVar("T", bound=BaseModel)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def ok(data, status: int = 200, **extra):
    body = {"data": data}
    body.update(extra)
    return json(body, status=status)


def err(message: str, status: int):
    return json({"error": message}, status=status)


def parse(model: type[T], request) -> tuple[T | None, object | None]:
    try:
        payload = request.json if isinstance(request.json, dict) else {}
        return model.model_validate(payload), None
    except ValidationError as exc:
        first = exc.errors()[0]
        loc = ".".join(str(part) for part in first.get("loc", []))
        message = first.get("msg", "Incorrect data")
        if loc:
            message = f"{loc}: {message}"
        return None, err(message, 400)


def cookie_secure() -> bool:
    return os.getenv("LIZX_COOKIE_SECURE", "0") == "1"


def set_auth_cookie(response, token: str) -> None:
    response.add_cookie(
        "lizx_token",
        token,
        path="/",
        max_age=60 * 60 * 24 * 14,
        httponly=True,
        samesite="Lax",
        secure=cookie_secure(),
    )


def clear_auth_cookie(response) -> None:
    response.delete_cookie("lizx_token", path="/")


def clean_email(value: str) -> str | None:
    email = value.strip().lower()
    if not EMAIL.match(email):
        return None
    return email


def enum_value(value) -> str:
    return value.value if hasattr(value, "value") else str(value)
