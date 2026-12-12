from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.security import (
    create_access_token,
    hash_password,
    verify_access_token,
    verify_password,
)


def test_password_hash_can_be_verified():
    password = "TestPassword123!"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)


def test_wrong_password_is_rejected():
    password_hash = hash_password("TestPassword123!")

    assert not verify_password("WrongPassword123!", password_hash)


def test_access_token_returns_seller_id(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-for-unit-tests-long-enough")

    token = create_access_token(42)

    assert verify_access_token(token) == 42


def test_invalid_access_token_is_rejected(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-for-unit-tests-long-enough")

    with pytest.raises(ValueError, match="Invalid or expired access token"):
        verify_access_token("not-a-valid-token")


def test_expired_access_token_is_rejected(monkeypatch):
    secret = "test-secret-for-unit-tests-long-enough"
    monkeypatch.setenv("JWT_SECRET", secret)

    expired = jwt.encode(
        {"sub": "42", "exp": datetime.now(UTC) - timedelta(minutes=5)},
        secret,
        algorithm="HS256",
    )

    with pytest.raises(ValueError, match="Invalid or expired access token"):
        verify_access_token(expired)


def test_unknown_hash_format_returns_false():
    assert not verify_password("any-password", "DEMO_ONLY_NOT_A_REAL_PASSWORD_HASH")
