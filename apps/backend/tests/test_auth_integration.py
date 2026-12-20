"""Parcours JWT sur PostgreSQL réel, entièrement annulé après le test."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.security import hash_password
from apps.backend.app.main import app
from database.models import User, UserRole
from database.session import engine


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("SAGECARE_RUN_DB_TESTS") != "1",
        reason="Définir SAGECARE_RUN_DB_TESTS=1 pour tester PostgreSQL réel.",
    ),
]


def test_complete_authentication_flow_with_rollback() -> None:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
    )
    admin = User(
        email="jwt-admin@example.com",
        password_hash=hash_password("StrongPass123"),
        first_name="JWT",
        last_name="Admin",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
    )
    inactive = User(
        email="jwt-inactive@example.com",
        password_hash=hash_password("StrongPass123"),
        first_name="JWT",
        last_name="Inactive",
        role=UserRole.CLIENT,
        is_active=False,
    )
    session.add_all([admin, inactive])
    session.flush()

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            wrong = client.post(
                "/api/v1/auth/login",
                json={"email": admin.email, "password": "WrongPass999"},
            )
            unknown = client.post(
                "/api/v1/auth/login",
                json={"email": "unknown@example.com", "password": "WrongPass999"},
            )
            assert wrong.status_code == unknown.status_code == 401
            assert wrong.json() == unknown.json()

            inactive_response = client.post(
                "/api/v1/auth/login",
                json={"email": inactive.email, "password": "StrongPass123"},
            )
            assert inactive_response.status_code == 403

            assert client.get("/api/v1/users/me").status_code == 401
            login = client.post(
                "/api/v1/auth/login",
                json={"email": admin.email, "password": "StrongPass123"},
            )
            assert login.status_code == 200
            first_tokens = login.json()
            authorization = {"Authorization": f"Bearer {first_tokens['access_token']}"}
            profile = client.get("/api/v1/users/me", headers=authorization)
            assert profile.status_code == 200
            assert profile.json()["email"] == admin.email
            assert client.get(
                "/api/v1/users/me",
                headers={"Authorization": f"Bearer {first_tokens['refresh_token']}"},
            ).status_code == 401

            rotated = client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": first_tokens["refresh_token"]},
            )
            assert rotated.status_code == 200
            second_tokens = rotated.json()
            assert second_tokens["refresh_token"] != first_tokens["refresh_token"]
            assert client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": first_tokens["refresh_token"]},
            ).status_code == 401

            assert client.post(
                "/api/v1/auth/logout",
                json={"refresh_token": second_tokens["refresh_token"]},
            ).status_code == 204
            assert client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": second_tokens["refresh_token"]},
            ).status_code == 401
    finally:
        app.dependency_overrides.clear()
        session.close()
        transaction.rollback()
        connection.close()
