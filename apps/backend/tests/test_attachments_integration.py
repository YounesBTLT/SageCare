"""Upload et permissions des pièces jointes avec stockage temporaire."""

import os
from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.config import settings
from apps.backend.app.core.security import create_access_token, hash_password
from apps.backend.app.main import app
from apps.backend.app.repositories import ticket_history_repository
from database.models import User, UserRole
from database.session import engine

pytestmark = [pytest.mark.integration, pytest.mark.skipif(os.getenv("SAGECARE_RUN_DB_TESTS") != "1", reason="Test PostgreSQL explicite")]


def test_secure_attachment_lifecycle(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    connection=engine.connect(); transaction=connection.begin()
    session=Session(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
    users={
        "client": User(email="file-client@example.com",password_hash=hash_password("StrongPass123"),first_name="File",last_name="Client",role=UserRole.CLIENT,is_active=True),
        "other": User(email="file-other@example.com",password_hash=hash_password("StrongPass123"),first_name="Other",last_name="Client",role=UserRole.CLIENT,is_active=True),
        "tech": User(email="file-tech@example.com",password_hash=hash_password("StrongPass123"),first_name="File",last_name="Tech",role=UserRole.TECHNICIAN,is_active=True),
        "other_tech": User(email="file-other-tech@example.com",password_hash=hash_password("StrongPass123"),first_name="Other",last_name="Tech",role=UserRole.TECHNICIAN,is_active=True),
        "admin": User(email="file-admin@example.com",password_hash=hash_password("StrongPass123"),first_name="File",last_name="Admin",role=UserRole.ADMIN,is_active=True),
    }
    session.add_all(users.values()); session.flush()
    def override()->Generator[Session,None,None]: yield session
    def headers(name):
        u=users[name]; return {"Authorization":f"Bearer {create_access_token(str(u.public_id),u.role)}"}
    app.dependency_overrides[get_db]=override
    try:
        with TestClient(app) as client:
            def new_ticket(owner, title):
                return client.post("/api/v1/tickets",headers=headers(owner),json={"title":title,"description":"Description suffisamment longue du fichier."}).json()
            ticket=new_ticket("client","Ticket avec fichier"); other_ticket=new_ticket("other","Autre ticket")
            public=client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("client"),
                data={"visibility":"public"},files={"file":("preuve.pdf",b"%PDF-1.4\npreuve", "application/pdf")})
            assert public.status_code==201
            public_item=public.json(); assert public_item["original_filename"]=="preuve.pdf"
            assert "storage_path" not in public_item and "sha256" not in public_item and "ticket_id" not in public_item
            assert list(tmp_path.rglob("*.pdf")) and list(tmp_path.rglob("*.pdf"))[0].name != "preuve.pdf"
            png_size=round(1.1*1024*1024)
            png_content=b"\x89PNG\r\n\x1a\n"+b"x"*(png_size-8)
            screenshot=client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("client"),
                data={"visibility":"public"},files={"file":("Erreur lors de la validation d’une facture.png",png_content,"image/png")})
            assert screenshot.status_code==201
            screenshot_item=screenshot.json()
            assert screenshot_item["original_filename"]=="Erreur lors de la validation d’une facture.png"
            assert screenshot_item["size_bytes"]==png_size
            assert client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("client"),data={"visibility":"internal"},files={"file":("secret.txt",b"secret","text/plain")}).status_code==403
            assert client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("other"),data={"visibility":"public"},files={"file":("x.txt",b"hello","text/plain")}).status_code==403
            assert client.post(
                f"/api/v1/tickets/{ticket['public_id']}/assign",
                headers=headers("admin"),
                json={"technician_public_id": str(users["tech"].public_id)},
            ).status_code == 200
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("other_tech")).status_code==403
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments/{public_item['public_id']}/download",headers=headers("other_tech")).status_code==403
            assert client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("tech"),data={"visibility":"public"},files={"file":("interdit.txt",b"interdit","text/plain")}).status_code==403
            internal=client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("admin"),data={"visibility":"internal"},files={"file":("diagnostic.log",b"diagnostic interne","text/plain")})
            assert internal.status_code==201
            internal_id=internal.json()["public_id"]
            technician_files=client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("tech")).json()
            assert "Erreur lors de la validation d’une facture.png" in {item["original_filename"] for item in technician_files["items"]}
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("client")).json()["total"]==2
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("admin")).json()["total"]==3
            download=client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments/{public_item['public_id']}/download",headers=headers("client"))
            assert download.status_code==200 and download.content.startswith(b"%PDF-")
            assert download.headers["x-content-type-options"]=="nosniff" and "attachment" in download.headers["content-disposition"]
            assert "preuve.pdf" in download.headers["content-disposition"]
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments/{public_item['public_id']}/download",headers=headers("admin")).status_code==200
            screenshot_download=client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments/{screenshot_item['public_id']}/download",headers=headers("tech"))
            assert screenshot_download.status_code==200 and len(screenshot_download.content)==png_size
            assert screenshot_download.headers["content-type"]=="image/png"
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments/{internal_id}/download",headers=headers("client")).status_code==404
            assert client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("admin"),data={"visibility":"public"},files={"file":("virus.exe",b"MZ","application/octet-stream")}).status_code==422
            assert client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("admin"),data={"visibility":"public"},files={"file":("../evil.pdf",b"%PDF-x","application/pdf")}).status_code==422
            monkeypatch.setattr(settings, "max_attachment_size_mb", 1)
            too_large=client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("admin"),data={"visibility":"public"},files={"file":("large.txt",b"x"*(1024*1024+1),"text/plain")})
            assert too_large.status_code==413
            monkeypatch.setattr(settings, "max_attachment_size_mb", 15)

            other_message=client.post(f"/api/v1/tickets/{other_ticket['public_id']}/messages",headers=headers("other"),json={"content":"message autre ticket","message_type":"public"}).json()
            wrong=client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("client"),data={"visibility":"public","message_public_id":other_message["public_id"]},files={"file":("wrong.txt",b"wrong","text/plain")})
            assert wrong.status_code==400
            history=client.get(f"/api/v1/tickets/{ticket['public_id']}/history",headers=headers("admin")).json()
            assert "attachment_added" in {item["event_type"] for item in history["items"]}
            assert client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments/{internal_id}/deactivate",headers=headers("admin")).status_code==204
            assert client.get(f"/api/v1/tickets/{ticket['public_id']}/attachments/{internal_id}/download",headers=headers("admin")).status_code==404
            assert any(path.name.endswith(".log") for path in tmp_path.rglob("*"))

            existing_files={p for p in tmp_path.rglob("*") if p.is_file()}
            monkeypatch.setattr(ticket_history_repository,"record_event",lambda *_a,**_k:(_ for _ in ()).throw(RuntimeError("database failure")))
            with pytest.raises(RuntimeError):
                client.post(f"/api/v1/tickets/{ticket['public_id']}/attachments",headers=headers("admin"),data={"visibility":"public"},files={"file":("orphan.txt",b"must be removed","text/plain")})
            assert {p for p in tmp_path.rglob("*") if p.is_file()}==existing_files
    finally:
        app.dependency_overrides.clear(); session.close(); transaction.rollback(); connection.close()
