"""Parcours API en lecture seule sur PostgreSQL réel."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("SAGECARE_RUN_DB_TESTS") != "1",
        reason="Définir SAGECARE_RUN_DB_TESTS=1 pour tester PostgreSQL réel.",
    ),
]


@pytest.fixture
def article_client():
    from sqlalchemy.orm import Session
    from apps.backend.app.api.dependencies import get_db
    from apps.backend.app.core.security import create_access_token, hash_password
    from apps.backend.app.main import app
    from database.models import User, UserRole
    from database.session import engine

    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
                tech = User(email="kb-reader@example.com", first_name="Test", last_name="Reader",
                            password_hash=hash_password(os.urandom(16).hex()),
                            role=UserRole.TECHNICIAN, is_active=True, is_verified=True)
                db.add(tech)
                db.flush()
                app.dependency_overrides[get_db] = lambda: db
                with TestClient(app) as client:
                    assert client.get("/api/v1/sage-articles").status_code == 401
                    token = create_access_token(str(tech.public_id), tech.role)
                    client.headers["Authorization"] = f"Bearer {token}"
                    yield client
        finally:
            app.dependency_overrides.pop(get_db, None)
            transaction.rollback()


def test_read_only_article_flow(article_client: TestClient) -> None:
    client = article_client

    list_response = client.get("/api/v1/sage-articles?page=1&page_size=10")
    assert list_response.status_code == 200
    listing = list_response.json()
    assert listing["page"] == 1
    assert listing["page_size"] == 10
    assert listing["total"] >= len(listing["items"])
    assert listing["items"], "La table sage_articles ne contient aucun article"

    article_uid = listing["items"][0]["article_uid"]
    detail_response = client.get(f"/api/v1/sage-articles/{article_uid}")
    assert detail_response.status_code == 200
    assert detail_response.json()["article_uid"] == article_uid
    assert "content_hash" not in detail_response.json()

    search_response = client.get(
        "/api/v1/sage-articles/search",
        params={"q": "index", "page": 1, "page_size": 20},
    )
    assert search_response.status_code == 200
    assert set(search_response.json()) == {
        "items",
        "page",
        "page_size",
        "total",
        "total_pages",
    }
