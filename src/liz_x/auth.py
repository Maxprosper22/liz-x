"""Passwords and signed session tokens. No extra crypto package."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path
from uuid import UUID

from liz_x.models import Role, User

ROOT = Path(__file__).resolve().parents[2]
PBKDF2_ROUNDS = 200_000


def _secret() -> bytes:
    env = os.getenv("LIZX_SECRET")
    if env:
        return env.encode()
    path = ROOT / "data" / "secret"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(secrets.token_bytes(32))
    return path.read_bytes()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), PBKDF2_ROUNDS
    )
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), PBKDF2_ROUNDS
    )
    return hmac.compare_digest(check.hex(), digest)


def make_token(user: User) -> str:
    role = user.role.value if isinstance(user.role, Role) else str(user.role)
    payload = {
        "uid": str(user.id),
        "role": role,
        "exp": int(time.time()) + 60 * 60 * 24 * 14,
    }
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def read_token(token: str) -> dict | None:
    try:
        body, sig = token.split(".", 1)
        expected = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig):
            return None
        padded = body + "=" * (-len(body) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded))
        if int(data["exp"]) < time.time():
            return None
        UUID(data["uid"])
        return data
    except (ValueError, KeyError, json.JSONDecodeError):
        return None


def bearer(request) -> str | None:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header.split(" ", 1)[1].strip() or None
    return request.cookies.get("lizx_token") or None


async def load_user(request) -> User | None:
    token = bearer(request)
    if not token:
        return None
    data = read_token(token)
    if not data:
        return None
    user = await User.get_or_none(id=data["uid"], active=True)
    return user


def role_value(user: User) -> str:
    return user.role.value if isinstance(user.role, Role) else str(user.role)


def is_staff(user: User | None) -> bool:
    return role_value(user) in {Role.EMPLOYEE.value, Role.MANAGER.value, Role.SUPERADMIN.value} if user else False


def is_manager(user: User | None) -> bool:
    return role_value(user) in {Role.MANAGER.value, Role.SUPERADMIN.value} if user else False


def is_super(user: User | None) -> bool:
    return bool(user) and role_value(user) == Role.SUPERADMIN.value
