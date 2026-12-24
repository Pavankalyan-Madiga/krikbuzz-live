from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services import auth_service
from app.core.security import hash_password, decode_access_token


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    return db


def create_mock_result(user=None):
    result = MagicMock()
    result.scalar_one_or_none.return_value = user
    return result


@pytest.mark.asyncio
async def test_register_user_successfully(mock_db):
    mock_db.execute.return_value = create_mock_result(None)

    user = await auth_service.register_user(
        db=mock_db,
        full_name="  Test User  ",
        email="  TEST@EXAMPLE.COM  ",
        password="TestPass123"
    )

    assert user.full_name == "Test User"
    assert user.email == "test@example.com"
    assert user.role == "fan"
    assert user.is_active is True
    assert user.hashed_password != "TestPass123"

    assert auth_service.verify_password(
        "TestPass123",
        user.hashed_password
    )

    mock_db.add.assert_called_once_with(user)
    mock_db.commit.assert_awaited_once()
    mock_db.refresh.assert_awaited_once_with(user)


@pytest.mark.asyncio
async def test_register_duplicate_email(mock_db):
    existing_user = SimpleNamespace(
        id=uuid4(),
        email="test@example.com"
    )

    mock_db.execute.return_value = create_mock_result(
        existing_user
    )

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.register_user(
            db=mock_db,
            full_name="Test User",
            email="test@example.com",
            password="TestPass123"
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Email already registered"

    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_login_user_successfully(mock_db):
    user_id = uuid4()

    user = SimpleNamespace(
        id=user_id,
        email="test@example.com",
        hashed_password=hash_password("TestPass123"),
        is_active=True,
        role="fan"
    )

    mock_db.execute.return_value = create_mock_result(user)

    result = await auth_service.login_user(
        db=mock_db,
        email="  TEST@EXAMPLE.COM  ",
        password="TestPass123"
    )

    assert result["token_type"] == "bearer"
    assert result["user"] == user

    payload = decode_access_token(result["access_token"])

    assert payload["sub"] == str(user_id)


@pytest.mark.asyncio
async def test_login_unknown_email(mock_db):
    mock_db.execute.return_value = create_mock_result(None)

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login_user(
            db=mock_db,
            email="unknown@example.com",
            password="TestPass123"
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Invalid email or password"


@pytest.mark.asyncio
async def test_login_wrong_password(mock_db):
    user = SimpleNamespace(
        id=uuid4(),
        email="test@example.com",
        hashed_password=hash_password("CorrectPass123"),
        is_active=True,
        role="fan"
    )

    mock_db.execute.return_value = create_mock_result(user)

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login_user(
            db=mock_db,
            email="test@example.com",
            password="WrongPass123"
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Invalid email or password"


@pytest.mark.asyncio
async def test_login_inactive_account(mock_db):
    user = SimpleNamespace(
        id=uuid4(),
        email="test@example.com",
        hashed_password=hash_password("TestPass123"),
        is_active=False,
        role="fan"
    )

    mock_db.execute.return_value = create_mock_result(user)

    with pytest.raises(HTTPException) as exc_info:
        await auth_service.login_user(
            db=mock_db,
            email="test@example.com",
            password="TestPass123"
        )

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == "Account is inactive"
