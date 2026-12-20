"""Fixtures communes sans accès implicite à PostgreSQL."""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(PROJECT_ROOT / "apps" / "backend" / ".env", override=False)
load_dotenv(PROJECT_ROOT / "services" / "airflow" / ".env", override=False)
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://test_user:test_password@localhost:5433/test_db",
)
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-at-least-32-characters")

from apps.backend.app.api.dependencies import get_db  # noqa: E402
from apps.backend.app.main import app  # noqa: E402


class DummySession:
    """Objet substitué aux sessions dans les tests API unitaires."""


@pytest.fixture
def dummy_db() -> DummySession:
    return DummySession()


@pytest.fixture
def client(dummy_db: DummySession) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Any, None, None]:
        yield dummy_db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def project_root() -> Path:
    return PROJECT_ROOT
