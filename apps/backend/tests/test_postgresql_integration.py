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


def test_read_only_article_flow() -> None:
    from apps.backend.app.main import app

    with TestClient(app) as client:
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
