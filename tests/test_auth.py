from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.core.security import ALGORITHM
from app.core.config import settings
from tests.conftest import register_and_login


def test_registration_login_and_me(client: TestClient):
    token = register_and_login(client, "alice@example.com", "Alice")
    response = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"
    assert "password_hash" not in response.json()


def test_duplicate_registration_and_invalid_credentials(client: TestClient):
    register_and_login(client, "alice@example.com")
    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Second Alice",
            "email": "alice@example.com",
            "password": "assessment-password-123",
        },
    )
    invalid = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "incorrect-password"},
    )
    assert duplicate.status_code == 409
    assert invalid.status_code == 401


def test_missing_invalid_and_expired_tokens(client: TestClient):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer not-a-token"}
    ).status_code == 401
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.secret_key,
        algorithm=ALGORITHM,
    )
    assert client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}
    ).status_code == 401
