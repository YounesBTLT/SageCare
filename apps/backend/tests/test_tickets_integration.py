"""Scénario tickets multirôle sur PostgreSQL, avec rollback global."""

import os
from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.security import create_access_token, hash_password
from apps.backend.app.main import app
from database.models import User, UserRole
from database.session import engine

pytestmark = [pytest.mark.integration, pytest.mark.skipif(
    os.getenv("SAGECARE_RUN_DB_TESTS") != "1",
    reason="Définir SAGECARE_RUN_DB_TESTS=1 pour tester PostgreSQL réel.")]


def test_complete_ticket_lifecycle_with_permissions_and_rollback() -> None:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    users = {
        "client1": User(email="ticket-client1@example.com", password_hash=hash_password("StrongPass123"), first_name="Client", last_name="One", role=UserRole.CLIENT, is_active=True),
        "client2": User(email="ticket-client2@example.com", password_hash=hash_password("StrongPass123"), first_name="Client", last_name="Two", role=UserRole.CLIENT, is_active=True),
        "tech1": User(email="ticket-tech1@example.com", password_hash=hash_password("StrongPass123"), first_name="Tech", last_name="One", role=UserRole.TECHNICIAN, is_active=True),
        "tech2": User(email="ticket-tech2@example.com", password_hash=hash_password("StrongPass123"), first_name="Tech", last_name="Two", role=UserRole.TECHNICIAN, is_active=True),
        "admin": User(email="ticket-admin@example.com", password_hash=hash_password("StrongPass123"), first_name="Admin", last_name="Root", role=UserRole.ADMIN, is_active=True),
    }
    session.add_all(users.values())
    session.flush()

    def db_override() -> Generator[Session, None, None]: yield session
    def headers(name):
        user = users[name]
        return {"Authorization": f"Bearer {create_access_token(str(user.public_id), user.role)}"}

    app.dependency_overrides[get_db] = db_override
    try:
        with TestClient(app) as client:
            payload = {"title": "Erreur de synchronisation", "description": "La synchronisation comptable reste bloquée.", "category": "Comptabilité", "product": "Sage 100"}
            created = client.post("/api/v1/tickets", json=payload, headers=headers("client1"))
            assert created.status_code == 201
            ticket = created.json()
            assert ticket["status"] == "open" and ticket["priority"] == "medium" and ticket["reference"].startswith("TCK-")
            public_id = ticket["public_id"]

            second = client.post("/api/v1/tickets", json={**payload, "title": "Deuxième incident"}, headers=headers("client1"))
            assert second.status_code == 201
            assert second.json()["reference"] != ticket["reference"]
            assert client.get(f"/api/v1/tickets/{public_id}", headers=headers("client1")).status_code == 200
            assert client.get(f"/api/v1/tickets/{public_id}", headers=headers("client2")).status_code == 403
            assert client.post(f"/api/v1/tickets/{public_id}/assign", json={"technician_public_id": str(users['tech1'].public_id)}, headers=headers("client1")).status_code == 403

            assert client.post(f"/api/v1/tickets/{public_id}/take", headers=headers("tech1")).status_code == 200
            assert client.patch(f"/api/v1/tickets/{public_id}/status", json={"status": "closed"}, headers=headers("tech1")).status_code == 409
            assert client.patch(f"/api/v1/tickets/{public_id}/priority", json={"priority": "critical"}, headers=headers("tech2")).status_code == 403
            assigned = client.post(f"/api/v1/tickets/{public_id}/assign", json={"technician_public_id": str(users['tech2'].public_id)}, headers=headers("admin"))
            assert assigned.status_code == 200
            assert assigned.json()["assigned_technician"]["public_id"] == str(users["tech2"].public_id)

            progress = client.patch(f"/api/v1/tickets/{public_id}/status", json={"status": "in_progress"}, headers=headers("tech2"))
            assert progress.status_code == 200
            no_summary = client.post(f"/api/v1/tickets/{public_id}/resolve", json={"resolution_summary": ""}, headers=headers("tech2"))
            assert no_summary.status_code == 422
            resolved = client.post(f"/api/v1/tickets/{public_id}/resolve", json={"resolution_summary": "Synchronisation relancée et contrôlée."}, headers=headers("tech2"))
            assert resolved.status_code == 200 and resolved.json()["resolved_at"]
            closed = client.post(f"/api/v1/tickets/{public_id}/close", headers=headers("client1"))
            assert closed.status_code == 200 and closed.json()["closed_at"]

            listing = client.get("/api/v1/tickets", params={"status": "closed", "search": "synchronisation", "page_size": 10}, headers=headers("admin"))
            assert listing.status_code == 200 and listing.json()["total"] == 1
            assert client.get("/api/v1/tickets?page_size=101", headers=headers("admin")).status_code == 422
            assert client.get("/api/v1/tickets").status_code == 401
    finally:
        app.dependency_overrides.clear()
        session.close()
        transaction.rollback()
        connection.close()
