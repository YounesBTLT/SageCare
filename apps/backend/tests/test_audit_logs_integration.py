"""Journal global : événements métier, filtres, pagination et permissions."""

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.security import create_access_token, hash_password
from apps.backend.app.main import app
from apps.backend.app.services import audit_service
from database.models import User, UserRole
from database.session import engine

pytestmark = [pytest.mark.integration, pytest.mark.skipif(os.getenv("SAGECARE_RUN_DB_TESTS") != "1", reason="Test PostgreSQL explicite")]


def test_global_audit_scenario_and_permissions(tmp_path, monkeypatch):
    from apps.backend.app.core.config import settings
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    connection=engine.connect(); transaction=connection.begin()
    session=Session(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    users={
        "client":User(email="audit-client@example.com",password_hash=hash_password("StrongPass123"),first_name="Audit",last_name="Client",role=UserRole.CLIENT,is_active=True),
        "tech":User(email="audit-tech@example.com",password_hash=hash_password("StrongPass123"),first_name="Audit",last_name="Tech",role=UserRole.TECHNICIAN,is_active=True),
        "admin":User(email="audit-admin@example.com",password_hash=hash_password("StrongPass123"),first_name="Audit",last_name="Admin",role=UserRole.ADMIN,is_active=True),
    }
    session.add_all(users.values()); session.flush()
    def override()->Generator[Session,None,None]: yield session
    def headers(name):
        user=users[name]; return {"Authorization":f"Bearer {create_access_token(str(user.public_id),user.role)}"}
    app.dependency_overrides[get_db]=override
    try:
        with TestClient(app) as client:
            ticket=client.post("/api/v1/tickets",headers=headers("client"),json={"title":"Erreur audit Sage","description":"Description suffisamment longue pour le journal global."})
            assert ticket.status_code==201; ticket_id=ticket.json()["public_id"]
            uploaded=client.post(f"/api/v1/tickets/{ticket_id}/attachments",headers=headers("client"),data={"visibility":"public"},files={"file":("capture.txt",b"capture","text/plain")})
            assert uploaded.status_code==201
            assert client.post(f"/api/v1/tickets/{ticket_id}/assign",headers=headers("admin"),json={"technician_public_id":str(users["tech"].public_id)}).status_code==200
            assert client.patch(f"/api/v1/tickets/{ticket_id}/status",headers=headers("tech"),json={"status":"in_progress"}).status_code==200
            audit_service.log_event(session,actor=users["admin"],action="AI_SETTINGS_UPDATED",resource_type="assistant_ai",resource_id="gemini",description="Configuration IA modifiée.",metadata={"provider":"gemini","api_key":"never-store-this","refresh_token":"never-store-token"});session.commit()

            response=client.get("/api/v1/admin/audit-logs?page=1&page_size=3",headers=headers("admin"))
            assert response.status_code==200; payload=response.json()
            assert payload["page"]==1 and payload["page_size"]==3 and payload["total"]>=5 and len(payload["items"])==3
            all_logs=client.get("/api/v1/admin/audit-logs?page_size=100",headers=headers("admin")).json()["items"]
            actions={item["action"] for item in all_logs}
            assert {"TICKET_CREATED","ATTACHMENT_UPLOADED","TICKET_ASSIGNED","TICKET_STATUS_CHANGED","AI_SETTINGS_UPDATED"}<=actions
            assert all_logs==sorted(all_logs,key=lambda item:item["created_at"],reverse=True)
            ai_log=next(item for item in all_logs if item["action"]=="AI_SETTINGS_UPDATED")
            serialized=str(ai_log).lower(); assert "never-store" not in serialized and "api_key" not in serialized and "refresh_token" not in serialized
            filtered=client.get("/api/v1/admin/audit-logs?resource_type=ticket&search=TCK",headers=headers("admin")).json()
            assert filtered["total"]>=1 and all(item["resource_type"]=="ticket" for item in filtered["items"])
            assert client.get("/api/v1/admin/audit-logs",headers=headers("client")).status_code==403
            assert client.get("/api/v1/admin/audit-logs",headers=headers("tech")).status_code==403
    finally:
        app.dependency_overrides.clear(); session.close(); transaction.rollback(); connection.close()
