"""Sécurité et priorité de la configuration IA administrable."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr

from apps.backend.app.api.dependencies import get_current_user, require_admin
from apps.backend.app.core.config import settings
from apps.backend.app.main import app
from apps.backend.app.services import ai_settings_service
from database.models import UserRole


def user(role):
    return SimpleNamespace(id=7, public_id=uuid4(), role=role, is_active=True)


@pytest.fixture
def encryption_key(monkeypatch):
    monkeypatch.setattr(settings, "settings_encryption_key", SecretStr(Fernet.generate_key().decode()))


def test_encrypted_storage_and_database_priority(monkeypatch, encryption_key):
    stored = {}
    monkeypatch.setattr(ai_settings_service.system_setting_repository, "get_by_key", lambda _s, key: stored.get(key))
    def upsert(_session, key, encrypted_value, updated_by_id):
        stored[key] = SimpleNamespace(encrypted_value=encrypted_value, updated_by_id=updated_by_id)
    monkeypatch.setattr(ai_settings_service.system_setting_repository, "upsert", upsert)
    session = SimpleNamespace(commit=lambda: None)
    secret = "test-secret-never-log"

    ai_settings_service.update_configuration(session, "gemini", SecretStr(secret), user(UserRole.ADMIN))
    encrypted = stored["llm_api_key:gemini"].encrypted_value

    assert encrypted != secret and secret not in encrypted
    key, source = ai_settings_service.resolve_api_key(session, "gemini")
    assert key.get_secret_value() == secret and source == "database"
    status = ai_settings_service.get_status(session)
    assert status["api_key_masked"] == "Clé API configurée"
    assert secret not in str(status)


def test_environment_fallback(monkeypatch):
    monkeypatch.setattr(ai_settings_service.system_setting_repository, "get_by_key", lambda *_: None)
    monkeypatch.setattr(settings, "gemini_api_key", SecretStr("environment-test-key"))
    key, source = ai_settings_service.resolve_api_key(object(), "gemini")
    assert key.get_secret_value() == "environment-test-key" and source == "environment"


def test_connection_success_and_controlled_failure(monkeypatch):
    fake_client = SimpleNamespace(models=SimpleNamespace(get=lambda **_kwargs: object()))
    import google.genai
    monkeypatch.setattr(google.genai, "Client", lambda **_kwargs: fake_client)
    assert ai_settings_service.test_connection("gemini", SecretStr("valid-test-key"))["success"]
    monkeypatch.setattr(google.genai, "Client", lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("network")))
    with pytest.raises(ai_settings_service.AISettingsError) as error:
        ai_settings_service.test_connection("gemini", SecretStr("invalid-test-key"))
    assert error.value.code == "LLM_PROVIDER_UNAVAILABLE"
    assert "invalid-test-key" not in str(error.value)


def test_admin_can_read_without_clear_key(client, monkeypatch):
    app.dependency_overrides[require_admin] = lambda: user(UserRole.ADMIN)
    monkeypatch.setattr(ai_settings_service, "get_status", lambda _db: {"provider":"gemini","api_key_configured":True,"api_key_masked":"Clé API configurée","source":"database"})
    response = client.get("/api/v1/admin/settings/ai")
    assert response.status_code == 200
    assert "api_key" not in response.json()
    assert "secret" not in response.text.lower()


@pytest.mark.parametrize("role", [UserRole.CLIENT, UserRole.TECHNICIAN])
def test_non_admin_is_forbidden(client, role):
    app.dependency_overrides[get_current_user] = lambda: user(role)
    assert client.get("/api/v1/admin/settings/ai").status_code == 403
    assert client.put("/api/v1/admin/settings/ai", json={"provider":"gemini","api_key":"not-a-real-key"}).status_code == 403
