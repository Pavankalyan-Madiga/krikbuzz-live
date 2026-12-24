from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

from fastapi import HTTPException

from app.api.v1.endpoints import auth as auth_endpoint


def create_test_user():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        role="fan",
        is_active=True
    )


def test_successful_registration(client, monkeypatch):

    user = create_test_user()

    mock_register = AsyncMock(return_value=user)

    monkeypatch.setattr(
        auth_endpoint,
        "register_user",
        mock_register
    )

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"
    assert response.json()["role"] == "fan"

    mock_register.assert_awaited_once()


def test_duplicate_email_registration(client, monkeypatch):

    mock_register = AsyncMock(
        side_effect=HTTPException(
            status_code=409,
            detail="Email already registered"
        )
    )

    monkeypatch.setattr(
        auth_endpoint,
        "register_user",
        mock_register
    )

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"


def test_successful_login(client, monkeypatch):

    user = create_test_user()

    mock_login = AsyncMock(
        return_value={
            "access_token": "test-access-token",
            "token_type": "bearer",
            "user": user
        }
    )

    monkeypatch.setattr(
        auth_endpoint,
        "login_user",
        mock_login
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"] == "test-access-token"
    assert response.json()["user"]["email"] == "test@example.com"


def test_invalid_login_credentials(client, monkeypatch):

    mock_login = AsyncMock(
        side_effect=HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    )

    monkeypatch.setattr(
        auth_endpoint,
        "login_user",
        mock_login
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_registration_rejects_invalid_email(client):

    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test User",
            "email": "invalid-email",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 422
