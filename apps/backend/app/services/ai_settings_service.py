"""Résolution et persistance chiffrée de la configuration LLM."""

from __future__ import annotations

import logging
from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr
from sqlalchemy.orm import Session

from apps.backend.app.core.config import settings
from apps.backend.app.repositories import system_setting_repository
from apps.backend.app.services import audit_service
from apps.backend.app.services.ticket_service import TicketServiceError
from database.models import User
from database.session import SessionLocal

LOGGER = logging.getLogger("sagecare.ai_settings")
PROVIDER_KEY = "llm_provider"


class AISettingsError(TicketServiceError):
    pass


def _api_key_key(provider: str) -> str:
    return f"llm_api_key:{provider}"


def _cipher() -> Fernet:
    secret = settings.settings_encryption_key
    if secret is None or not secret.get_secret_value().strip():
        raise AISettingsError(
            "SETTINGS_ENCRYPTION_NOT_CONFIGURED",
            "Le chiffrement des paramètres sensibles n'est pas configuré.",
            503,
        )
    try:
        return Fernet(secret.get_secret_value().strip().encode("ascii"))
    except (ValueError, UnicodeError) as exc:
        raise AISettingsError(
            "SETTINGS_ENCRYPTION_INVALID",
            "La configuration de chiffrement des paramètres est invalide.",
            503,
        ) from exc


def encrypt_value(value: str) -> str:
    return _cipher().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_value(value: str) -> str:
    try:
        return _cipher().decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeError, ValueError) as exc:
        raise AISettingsError(
            "SETTINGS_DECRYPTION_FAILED",
            "Un paramètre sensible enregistré ne peut pas être déchiffré.",
            503,
        ) from exc


def _environment_key(provider: str) -> str:
    secret = settings.gemini_api_key if provider == "gemini" else settings.llm_api_key
    return secret.get_secret_value().strip() if secret else ""


def get_active_provider(session: Session) -> str:
    stored = system_setting_repository.get_by_key(session, PROVIDER_KEY)
    return decrypt_value(stored.encrypted_value) if stored else settings.llm_provider


def resolve_api_key(session: Session, provider: str) -> tuple[SecretStr | None, str]:
    stored = system_setting_repository.get_by_key(session, _api_key_key(provider))
    if stored:
        return SecretStr(decrypt_value(stored.encrypted_value)), "database"
    fallback = _environment_key(provider)
    return (SecretStr(fallback), "environment") if fallback else (None, "none")


def resolve_active_configuration() -> tuple[str, SecretStr]:
    with SessionLocal() as session:
        provider = get_active_provider(session)
        key, _source = resolve_api_key(session, provider)
    if key is None or not key.get_secret_value():
        raise AISettingsError("LLM_NOT_CONFIGURED", "Le fournisseur IA n'est pas configuré.", 503)
    return provider, key


def get_status(session: Session) -> dict:
    provider = get_active_provider(session)
    key, source = resolve_api_key(session, provider)
    return {
        "provider": provider,
        "api_key_configured": key is not None,
        "api_key_masked": "Clé API configurée" if key else None,
        "source": source,
    }


def update_configuration(session: Session, provider: str, api_key: SecretStr, admin: User) -> dict:
    plain = api_key.get_secret_value().strip()
    if not plain:
        raise AISettingsError("INVALID_API_KEY", "La clé API ne peut pas être vide.", 422)
    system_setting_repository.upsert(session, PROVIDER_KEY, encrypt_value(provider), admin.id)
    system_setting_repository.upsert(session, _api_key_key(provider), encrypt_value(plain), admin.id)
    audit_service.log_event(session, actor=admin, action="AI_SETTINGS_UPDATED", resource_type="assistant_ai", resource_id=provider, description=f"Configuration du fournisseur {provider} modifiée.", metadata={"provider": provider})
    session.commit()
    LOGGER.info("Configuration de l'assistant IA modifiée admin=%s provider=%s", admin.public_id, provider)
    return {"success": True, "provider": provider, "api_key_configured": True}


def test_connection(provider: str, api_key: SecretStr) -> dict:
    plain = api_key.get_secret_value().strip()
    try:
        if provider == "gemini":
            from google import genai
            client = genai.Client(api_key=plain)
            client.models.get(model=settings.gemini_model)
        elif provider == "openai":
            import httpx
            response = httpx.get(
                f"https://api.openai.com/v1/models/{settings.llm_model}",
                headers={"Authorization": f"Bearer {plain}"},
                timeout=settings.llm_timeout_seconds,
            )
            if response.status_code in {401, 403}:
                raise AISettingsError("INVALID_API_KEY", "Clé API invalide.", 422)
            response.raise_for_status()
        else:
            raise AISettingsError("UNSUPPORTED_LLM_PROVIDER", "Fournisseur IA non pris en charge.", 422)
    except AISettingsError:
        raise
    except Exception as exc:
        status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        if status in {400, 401, 403} or any(word in type(exc).__name__.lower() for word in ("permission", "auth")):
            raise AISettingsError("INVALID_API_KEY", "Clé API invalide.", 422) from exc
        raise AISettingsError("LLM_PROVIDER_UNAVAILABLE", "Impossible de contacter le fournisseur IA.", 503) from exc
    return {"success": True, "message": "Clé API valide."}
