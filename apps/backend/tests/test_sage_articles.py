"""Tests HTTP des articles, sans écriture dans PostgreSQL."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from apps.backend.app.api.dependencies import get_current_user
from apps.backend.app.core.exceptions import SageArticleNotFoundError
from apps.backend.app.schemas.sage_article import SageArticleListResponse
from apps.backend.app.services import sage_article_service
from database.models import UserRole


NOW = datetime(2026, 7, 17, tzinfo=UTC)


@pytest.fixture(autouse=True)
def authenticated_technician(client: TestClient):
    client.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        public_id="technician-test", role=UserRole.TECHNICIAN
    )
    yield
    client.app.dependency_overrides.pop(get_current_user, None)


def article(uid: str = "sage-001", **overrides) -> SimpleNamespace:
    values = dict(
        article_uid=uid,
        probleme="Erreur d'index Sage",
        produit="Sage 100",
        cause_probable=None,
        solution="Reconstruire l'index.",
        etapes_resolution="Ouvrir les outils puis reconstruire.",
        mots_cles="index, sage",
        question_possible="Comment reconstruire un index ?",
        type_document="Article technique",
        source_url="https://example.invalid/article",
        texte_rag="Problème: erreur d'index. Solution: reconstruire l'index.",
        content_hash="secret-technical-hash",
        created_at=NOW,
        updated_at=NOW,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def paginated_result() -> SageArticleListResponse:
    return SageArticleListResponse(
        items=[article()], page=1, page_size=20, total=1, total_pages=1
    )


def test_client_cannot_open_article_directly(client: TestClient) -> None:
    client.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        public_id="client-test", role=UserRole.CLIENT
    )
    response = client.get("/api/v1/sage-articles/sage-001")
    assert response.status_code == 403


def test_unauthenticated_user_cannot_open_article(client: TestClient) -> None:
    client.app.dependency_overrides.pop(get_current_user, None)
    response = client.get("/api/v1/sage-articles/sage-001")
    assert response.status_code == 401


def test_list_articles_returns_paginated_contract(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        sage_article_service, "list_sage_articles", lambda *_args, **_kwargs: paginated_result()
    )

    response = client.get("/api/v1/sage-articles")

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"items", "page", "page_size", "total", "total_pages"}
    assert payload["total"] == 1
    assert payload["items"][0]["article_uid"] == "sage-001"
    assert "content_hash" not in payload["items"][0]


def test_invalid_page_returns_422(client: TestClient) -> None:
    assert client.get("/api/v1/sage-articles?page=0").status_code == 422


def test_oversized_page_returns_422(client: TestClient) -> None:
    response = client.get("/api/v1/sage-articles?page_size=101")
    assert response.status_code == 422


def test_get_existing_article(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        sage_article_service, "get_sage_article", lambda *_args, **_kwargs: article()
    )

    response = client.get("/api/v1/sage-articles/sage-001")

    assert response.status_code == 200
    assert response.json()["article_uid"] == "sage-001"
    assert "content_hash" not in response.json()
    assert "id" not in response.json()
    assert response.json()["source_url"] == "https://example.invalid/article"


def test_get_article_serializes_nullable_and_empty_fields(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        sage_article_service,
        "get_sage_article",
        lambda *_args, **_kwargs: article(
            cause_probable=None,
            solution=None,
            etapes_resolution="",
            mots_cles="",
        ),
    )

    response = client.get("/api/v1/sage-articles/sage-001")

    assert response.status_code == 200
    payload = response.json()
    assert payload["cause_probable"] is None
    assert payload["solution"] is None
    assert payload["etapes_resolution"] == ""
    assert payload["mots_cles"] == ""


def test_get_missing_article_returns_404(client: TestClient, monkeypatch) -> None:
    def missing(*_args, **_kwargs):
        raise SageArticleNotFoundError("missing")

    monkeypatch.setattr(sage_article_service, "get_sage_article", missing)

    response = client.get("/api/v1/sage-articles/missing")

    assert response.status_code == 404
    assert response.json() == {
        "detail": {
            "code": "SAGE_ARTICLE_NOT_FOUND",
            "message": "Article Sage introuvable",
        }
    }


def test_search_returns_valid_structure(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        sage_article_service,
        "search_sage_articles",
        lambda *_args, **_kwargs: paginated_result(),
    )

    response = client.get("/api/v1/sage-articles/search?q=index")

    assert response.status_code == 200
    assert response.json()["items"][0]["probleme"] == "Erreur d'index Sage"
    assert "DATABASE_URL" not in response.text
    assert "test_password" not in response.text
