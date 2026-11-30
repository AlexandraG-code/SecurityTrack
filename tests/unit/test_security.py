from datetime import UTC, datetime, timedelta

from jose import jwt

from src.core.config import get_settings
from src.core.security import (
    ALGORITHM,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def _sign(payload: dict, secret: str | None = None) -> str:
    secret = secret or get_settings().jwt_secret.get_secret_value()
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def _in_minutes(minutes: int) -> datetime:
    return datetime.now(UTC) + timedelta(minutes=minutes)


def test_password_is_hashed_and_verified():
    hashed = hash_password("secure123")

    assert hashed != "secure123"
    assert verify_password("secure123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_too_long_password_does_not_match():
    assert not verify_password("a" * 73, hash_password("a" * 72))


def test_token_round_trip():
    assert decode_access_token(create_access_token(42)) == 42


def test_invalid_tokens_are_rejected():
    assert decode_access_token("not-a-token") is None
    assert decode_access_token(_sign({"sub": "1", "exp": _in_minutes(-1)})) is None
    assert decode_access_token(_sign({"sub": "1", "exp": _in_minutes(5)}, "x" * 40)) is None
    assert decode_access_token(_sign({"sub": "1"})) is None
    assert decode_access_token(_sign({"exp": _in_minutes(5)})) is None
    assert decode_access_token(_sign({"sub": "abc", "exp": _in_minutes(5)})) is None
