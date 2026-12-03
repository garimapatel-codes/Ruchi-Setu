"""Password hashing and JWT helpers."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Return a secure hash of a password."""
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against its stored hash."""
    return _password_hash.verify(password, password_hash)


def create_access_token(seller_id: int) -> str:
    """Create a signed JWT for a seller."""
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is not configured.")

    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(seller_id),
        "iat": now,
        "exp": now + timedelta(hours=24),
    }
    return jwt.encode(payload, secret, algorithm="HS256")

def verify_access_token(token: str) -> int:
    """Verify a seller's JWT and return their seller ID."""
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is not configured.")

    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        seller_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("Invalid or expired access token.") from exc

    return seller_id