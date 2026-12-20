"""Parcours sécurisé de modification du profil sur PostgreSQL réel."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.security import hash_password
from apps.backend.app.main import app
from database.models import AuditLog, User, UserRole
from database.session import engine

pytestmark = [pytest.mark.integration, pytest.mark.skipif(os.getenv("SAGECARE_RUN_DB_TESTS") != "1", reason="Définir SAGECARE_RUN_DB_TESTS=1 pour tester PostgreSQL réel.")]


def test_client_can_update_only_own_profile_and_password() -> None:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    client_user = User(email="profile-client@example.com", password_hash=hash_password("OldPassword123"), first_name="Ancien", last_name="Nom", role=UserRole.CLIENT, is_active=True, is_verified=True)
    other_user = User(email="profile-other@example.com", password_hash=hash_password("OtherPassword123"), first_name="Autre", last_name="Client", role=UserRole.CLIENT, is_active=True, is_verified=True)
    session.add_all([client_user, other_user]); session.flush()

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as api:
            login = api.post("/api/v1/auth/login", json={"email": client_user.email, "password": "OldPassword123"})
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            forbidden = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Test", "last_name": "Client", "email": client_user.email, "role": "admin"})
            assert forbidden.status_code == 422
            duplicate = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Test", "last_name": "Client", "email": other_user.email})
            assert duplicate.status_code == 400

            updated = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Nouveau", "last_name": "Client", "email": "profile-updated@example.com"})
            assert updated.status_code == 200
            assert updated.json()["first_name"] == "Nouveau"
            assert updated.json()["email"] == "profile-updated@example.com"
            assert updated.json()["role"] == "client"

            wrong = api.patch("/api/v1/users/me/password", headers=headers, json={"current_password": "WrongPassword123", "new_password": "NewPassword123"})
            assert wrong.status_code == 400
            weak = api.patch("/api/v1/users/me/password", headers=headers, json={"current_password": "OldPassword123", "new_password": "tropcourt"})
            assert weak.status_code == 400
            changed = api.patch("/api/v1/users/me/password", headers=headers, json={"current_password": "OldPassword123", "new_password": "NewPassword123"})
            assert changed.status_code == 204

            assert api.post("/api/v1/auth/login", json={"email": "profile-updated@example.com", "password": "OldPassword123"}).status_code == 401
            assert api.post("/api/v1/auth/login", json={"email": "profile-updated@example.com", "password": "NewPassword123"}).status_code == 200
            actions = set(session.execute(select(AuditLog.action).where(AuditLog.resource_id == str(client_user.public_id))).scalars())
            assert {"PROFILE_UPDATED", "EMAIL_CHANGED", "PASSWORD_CHANGED"} <= actions
    finally:
        app.dependency_overrides.clear(); session.close(); transaction.rollback(); connection.close()


def test_technician_can_update_only_own_profile_and_password() -> None:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    technician = User(email="profile-tech@example.com", password_hash=hash_password("OldPassword123"), first_name="Ancien", last_name="Technicien", role=UserRole.TECHNICIAN, is_active=True, is_verified=True)
    other_user = User(email="profile-other-tech@example.com", password_hash=hash_password("OtherPassword123"), first_name="Autre", last_name="Utilisateur", role=UserRole.CLIENT, is_active=True, is_verified=True)
    session.add_all([technician, other_user]); session.flush()

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as api:
            login = api.post("/api/v1/auth/login", json={"email": technician.email, "password": "OldPassword123"})
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            assert api.get("/api/v1/users/me", headers=headers).json()["role"] == "technician"

            forbidden_role = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Ahmed", "last_name": "Benali", "email": technician.email, "role": "admin"})
            forbidden_active = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Ahmed", "last_name": "Benali", "email": technician.email, "is_active": False})
            assert forbidden_role.status_code == 422
            assert forbidden_active.status_code == 422

            duplicate = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Ahmed", "last_name": "Benali", "email": other_user.email})
            assert duplicate.status_code == 400
            updated = api.patch("/api/v1/users/me", headers=headers, json={"first_name": "Ahmed", "last_name": "Benali", "email": "profile-tech-updated@example.com"})
            assert updated.status_code == 200
            assert updated.json()["role"] == "technician"
            assert updated.json()["is_active"] is True
            assert technician.first_name == "Ahmed" and other_user.first_name == "Autre"

            assert api.patch("/api/v1/users/me/password", headers=headers, json={"current_password": "WrongPassword123", "new_password": "NewPassword123"}).status_code == 400
            assert api.patch("/api/v1/users/me/password", headers=headers, json={"current_password": "OldPassword123", "new_password": "NewPassword123"}).status_code == 204
            assert api.post("/api/v1/auth/login", json={"email": "profile-tech-updated@example.com", "password": "OldPassword123"}).status_code == 401
            assert api.post("/api/v1/auth/login", json={"email": "profile-tech-updated@example.com", "password": "NewPassword123"}).status_code == 200
            actions = set(session.execute(select(AuditLog.action).where(AuditLog.resource_id == str(technician.public_id))).scalars())
            assert {"PROFILE_UPDATED", "EMAIL_CHANGED", "PASSWORD_CHANGED"} <= actions
    finally:
        app.dependency_overrides.clear(); session.close(); transaction.rollback(); connection.close()
