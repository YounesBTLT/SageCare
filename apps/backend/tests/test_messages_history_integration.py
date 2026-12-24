"""Messages, notes internes et audit sur PostgreSQL avec rollback."""

import os
from collections.abc import Generator
from uuid import UUID
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.security import create_access_token, hash_password
from apps.backend.app.main import app
from apps.backend.app.repositories import ticket_history_repository
from apps.backend.app.services import ticket_service
from database.models import TicketPriority, User, UserRole
from database.session import engine

pytestmark = [pytest.mark.integration, pytest.mark.skipif(os.getenv("SAGECARE_RUN_DB_TESTS") != "1", reason="Test PostgreSQL explicite")]


def test_messages_visibility_history_and_atomicity(monkeypatch) -> None:
    connection = engine.connect(); transaction = connection.begin()
    session = Session(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    users = {
        "client": User(email="message-client@example.com", password_hash=hash_password("StrongPass123"), first_name="Client", last_name="Message", role=UserRole.CLIENT, is_active=True),
        "other": User(email="message-other@example.com", password_hash=hash_password("StrongPass123"), first_name="Other", last_name="Client", role=UserRole.CLIENT, is_active=True),
        "tech": User(email="message-tech@example.com", password_hash=hash_password("StrongPass123"), first_name="Tech", last_name="Support", role=UserRole.TECHNICIAN, is_active=True),
        "admin": User(email="message-admin@example.com", password_hash=hash_password("StrongPass123"), first_name="Admin", last_name="Audit", role=UserRole.ADMIN, is_active=True),
    }
    session.add_all(users.values()); session.flush()
    def override() -> Generator[Session, None, None]: yield session
    def headers(name):
        user=users[name]; return {"Authorization": f"Bearer {create_access_token(str(user.public_id), user.role)}"}
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            payload = {"title": "Incident de paie", "description": "Le calcul de paie produit une erreur bloquante."}
            rejected = client.post("/api/v1/tickets", headers=headers("client"), json={**payload, "priority": "medium"})
            assert rejected.status_code == 422
            created = client.post("/api/v1/tickets", headers=headers("client"), json=payload)
            assert created.status_code == 201
            ticket_id = created.json()["public_id"]
            message = client.post(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("client"), json={"content":"Voici le message affiché.", "message_type":"public"})
            assert message.status_code == 201 and "author_id" not in message.json()
            assert client.post(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("client"), json={"content":"secret", "message_type":"internal_note"}).status_code == 403
            assert client.post(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("client"), json={"content":"system", "message_type":"system"}).status_code == 403
            assert client.post(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("other"), json={"content":"Intrusion", "message_type":"public"}).status_code == 403
            assert client.post(f"/api/v1/tickets/{ticket_id}/take", headers=headers("tech")).status_code == 200
            assert client.post(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("tech"), json={"content":"Nous analysons le problème.", "message_type":"public"}).status_code == 201
            note = client.post(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("tech"), json={"content":"Diagnostic technique interne.", "message_type":"internal_note"})
            assert note.status_code == 201

            client_notifications = client.get("/api/v1/notifications", headers=headers("client"))
            assert client_notifications.status_code == 200
            client_types = {item["notification_type"] for item in client_notifications.json()["items"]}
            assert "ticket_created" in client_types and "ticket_message_received" in client_types
            assert "ticket_internal_event" not in client_types
            assert not ({"id", "recipient_id", "actor_id", "ticket_id", "metadata"} & client_notifications.json()["items"][0].keys())
            admin_notifications = client.get("/api/v1/notifications", headers=headers("admin")).json()
            admin_types = {item["notification_type"] for item in admin_notifications["items"]}
            assert "ticket_message_received" in admin_types
            assert "ticket_internal_event" in admin_types
            foreign_id = client_notifications.json()["items"][0]["public_id"]
            assert client.get(f"/api/v1/notifications/{foreign_id}", headers=headers("other")).status_code == 404
            assert client.get("/api/v1/notifications?page=0", headers=headers("client")).status_code == 422
            unread = client.get("/api/v1/notifications/unread-count", headers=headers("client")).json()["unread_count"]
            assert unread >= 2
            marked = client.patch(f"/api/v1/notifications/{foreign_id}/read", headers=headers("client"))
            assert marked.status_code == 200 and marked.json()["is_read"] and marked.json()["read_at"]
            read_all = client.post("/api/v1/notifications/read-all", headers=headers("client"))
            assert read_all.status_code == 200
            assert client.get("/api/v1/notifications/unread-count", headers=headers("client")).json()["unread_count"] == 0
            archived = client.post(f"/api/v1/notifications/{foreign_id}/archive", headers=headers("client"))
            assert archived.status_code == 200 and archived.json()["is_archived"]
            visible_ids = {item["public_id"] for item in client.get("/api/v1/notifications", headers=headers("client")).json()["items"]}
            assert foreign_id not in visible_ids
            archived_ids = {item["public_id"] for item in client.get("/api/v1/notifications?include_archived=true", headers=headers("client")).json()["items"]}
            assert foreign_id in archived_ids

            client_messages = client.get(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("client")).json()
            assert client_messages["total"] == 2
            assert {m["message_type"] for m in client_messages["items"]} == {"public"}
            admin_messages = client.get(f"/api/v1/tickets/{ticket_id}/messages", headers=headers("admin")).json()
            assert admin_messages["total"] == 3
            assert "internal_note" in {m["message_type"] for m in admin_messages["items"]}

            assert client.patch(f"/api/v1/tickets/{ticket_id}/status", headers=headers("tech"), json={"status":"in_progress"}).status_code == 200
            assert client.patch(f"/api/v1/tickets/{ticket_id}/priority", headers=headers("tech"), json={"priority":"high"}).status_code == 200
            assert client.post(f"/api/v1/tickets/{ticket_id}/resolve", headers=headers("tech"), json={"resolution_summary":"Configuration corrigée."}).status_code == 200
            assert client.post(f"/api/v1/tickets/{ticket_id}/close", headers=headers("client")).status_code == 200

            public_history = client.get(f"/api/v1/tickets/{ticket_id}/history?public_only=false", headers=headers("client")).json()
            assert all("old_value" not in item and "metadata" not in item for item in public_history["items"])
            assert "priority_changed" not in {item["event_type"] for item in public_history["items"]}
            full_history = client.get(f"/api/v1/tickets/{ticket_id}/history", headers=headers("admin")).json()
            types = {item["event_type"] for item in full_history["items"]}
            assert {"created", "assigned", "message_added", "internal_note_added", "status_changed", "priority_changed", "resolved", "closed"} <= types
            status_events = [item for item in full_history["items"] if item["event_type"] == "status_changed"]
            assert any(item["old_value"] == "open" and item["new_value"] == "in_progress" for item in status_events)
            assert client.get(f"/api/v1/tickets/{ticket_id}/history?page_size=101", headers=headers("admin")).status_code == 422
            assert client.get(f"/api/v1/tickets/{ticket_id}/messages").status_code == 401

            ticket = ticket_service._get(session, UUID(created.json()["public_id"]))
            old_priority = ticket.priority
            nested = session.begin_nested()
            monkeypatch.setattr(ticket_history_repository, "record_event", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("audit failure")))
            with pytest.raises(RuntimeError):
                ticket_service.change_priority(session, ticket.public_id, users["admin"], TicketPriority.CRITICAL)
            nested.rollback(); session.refresh(ticket)
            assert ticket.priority == old_priority
    finally:
        app.dependency_overrides.clear(); session.close(); transaction.rollback(); connection.close()
