import pytest
from jose import JWTError

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


def test_hash_password():
    password = "TestPass123"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert hashed_password.startswith("$2")


def test_verify_correct_password():
    password = "TestPass123"

    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_verify_incorrect_password():
    password = "TestPass123"

    hashed_password = hash_password(password)

    assert verify_password("WrongPassword123", hashed_password) is False


def test_create_access_token():
    user_id = "12345678-1234-1234-1234-123456789012"

    token = create_access_token(user_id)

    assert isinstance(token, str)
    assert len(token) > 0


def test_decode_access_token():
    user_id = "12345678-1234-1234-1234-123456789012"

    token = create_access_token(user_id)

    payload = decode_access_token(token)

    assert payload["sub"] == user_id
    assert "exp" in payload


def test_decode_invalid_token():
    with pytest.raises(JWTError):
        decode_access_token("invalid.token.value")


def test_decode_expired_token():
    user_id = "12345678-1234-1234-1234-123456789012"

    expired_token = create_access_token(
        user_id,
        expires_minutes=-1
    )

    with pytest.raises(JWTError):
        decode_access_token(expired_token)
