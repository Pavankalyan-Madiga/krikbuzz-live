from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import JWTError

from app.core.dependencies import get_current_user, require_role


def make_credentials(token="test-token"):
    return HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token
    )


def make_user(role="fan", active=True):
    return SimpleNamespace(
        id=uuid4(),
        role=role,
        is_active=active
    )


def make_db(user=None):
    db = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = user
    db.execute = AsyncMock(return_value=result)
    return db


@pytest.mark.asyncio
async def test_get_current_user_success():
    user = make_user()
    db = make_db(user)

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"sub": str(user.id)}
    ):
        result = await get_current_user(
            make_credentials(),
            db
        )

    assert result is user
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_current_user_missing_user_id():
    db = make_db()

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={}
    ):
        with pytest.raises(HTTPException) as exc:
            await get_current_user(
                make_credentials(),
                db
            )

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid authentication token"
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_current_user_invalid_jwt():
    db = make_db()

    with patch(
        "app.core.dependencies.decode_access_token",
        side_effect=JWTError()
    ):
        with pytest.raises(HTTPException) as exc:
            await get_current_user(
                make_credentials(),
                db
            )

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid or expired token"
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_current_user_invalid_uuid():
    db = make_db()

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"sub": "invalid-uuid"}
    ):
        with pytest.raises(HTTPException) as exc:
            await get_current_user(
                make_credentials(),
                db
            )

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid or expired token"
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_current_user_missing_user():
    db = make_db(user=None)

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"sub": str(uuid4())}
    ):
        with pytest.raises(HTTPException) as exc:
            await get_current_user(
                make_credentials(),
                db
            )

    assert exc.value.status_code == 401
    assert exc.value.detail == "User not found or inactive"


@pytest.mark.asyncio
async def test_get_current_user_inactive_user():
    user = make_user(active=False)
    db = make_db(user)

    with patch(
        "app.core.dependencies.decode_access_token",
        return_value={"sub": str(user.id)}
    ):
        with pytest.raises(HTTPException) as exc:
            await get_current_user(
                make_credentials(),
                db
            )

    assert exc.value.status_code == 401
    assert exc.value.detail == "User not found or inactive"


@pytest.mark.asyncio
async def test_require_role_success():
    user = make_user(role="admin")
    role_checker = require_role("admin")

    result = await role_checker(current_user=user)

    assert result is user


@pytest.mark.asyncio
async def test_require_role_forbidden():
    user = make_user(role="fan")
    role_checker = require_role("admin")

    with pytest.raises(HTTPException) as exc:
        await role_checker(current_user=user)

    assert exc.value.status_code == 403
    assert exc.value.detail == (
        "You do not have permission to access this resource"
    )


@pytest.mark.asyncio
async def test_require_role_fan_success():
    user = make_user(role="fan")
    role_checker = require_role("fan")

    result = await role_checker(current_user=user)

    assert result is user
