import datetime as dt
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from core.settings import settings
from utils.common import utcnow

password_hash = PasswordHash((BcryptHasher(),))  # ruff: ignore[UP034]


def get_password_hash(raw_password: str) -> str:
    """Hash password."""
    return password_hash.hash(raw_password)


def verify_password(raw_password: str, hashed_password: str) -> bool:
    """Verify raw password with already hashed one."""
    return password_hash.verify(raw_password, hashed_password)


def create_access_token(data: dict[str, Any], expires_td: dt.timedelta | None = None) -> str:
    """Create access JWT for User authorization."""
    token_expires = utcnow()
    token_expires += expires_td if expires_td else dt.timedelta(seconds=settings.access_token_expire_seconds)
    data.update({'exp': token_expires})

    return jwt.encode(data, key=settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict[str, Any] | None:
    """Decode JWT into dictionary."""
    try:
        return jwt.decode(token, key=settings.secret_key, algorithms=[settings.algorithm])
    except jwt.PyJWTError:
        return None
