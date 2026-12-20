"""Tests des routes de santé."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "sagecare-api",
        "version": "0.1.0",
    }


def test_health_never_exposes_database_url(client: TestClient) -> None:
    response_text = client.get("/health").text

    assert "DATABASE_URL" not in response_text
    assert "test_password" not in response_text
    assert "postgresql" not in response_text


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("SAGECARE_RUN_DB_TESTS") != "1",
    reason="Définir SAGECARE_RUN_DB_TESTS=1 pour tester PostgreSQL réel.",
)
def test_database_health_with_real_postgresql() -> None:
    from apps.backend.app.main import app

    with TestClient(app) as integration_client:
        response = integration_client.get("/api/v1/health/database")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"]
    assert payload["user"]
    assert "password" not in response.text.lower()
