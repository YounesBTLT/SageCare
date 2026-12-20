"""Hashage et validation locale des mots de passe."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError
from pwdlib import PasswordHash

from apps.backend.app.core.config import settings
from database.models.enums import UserRole


MAX_PASSWORD_LENGTH = 128
PASSWORD_HASH = PasswordHash.recommended()


class WeakPasswordError(ValueError):
    """Mot de passe ne respectant pas la politique minimale."""

    code = "WEAK_PASSWORD"


def validate_password(password: str, min_length: int = 10) -> None:
    """Applique une politique simple, explicable et compatible Argon2."""
    if len(password) < min_length:
        raise WeakPasswordError(
            f"Le mot de passe doit contenir au moins {min_length} caractères."
        )
    if len(password) > MAX_PASSWORD_LENGTH:
        raise WeakPasswordError(
            f"Le mot de passe ne peut pas dépasser {MAX_PASSWORD_LENGTH} caractères."
        )
    if not any(character.isalpha() for character in password):
        raise WeakPasswordError("Le mot de passe doit contenir au moins une lettre.")
    if not any(character.isdigit() for character in password):
        raise WeakPasswordError("Le mot de passe doit contenir au moins un chiffre.")


def hash_password(password: str) -> str:
    """Produit un hash Argon2 non réversible."""
    return PASSWORD_HASH.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Vérifie un mot de passe sans exposer le hash."""
    return PASSWORD_HASH.verify(plain_password, password_hash)


class TokenSecurityError(ValueError):
    code = "TOKEN_INVALID"


class TokenExpiredError(TokenSecurityError):
    code = "TOKEN_EXPIRED"


def _encode_token(subject: str, token_type: str, expires_delta: timedelta, **claims: Any) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "jti": str(claims.pop("jti", uuid4())),
        **claims,
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def create_access_token(
    subject: str,
    role: UserRole,
    additional_claims: dict[str, Any] | None = None,
) -> str:
    claims = dict(additional_claims or {})
    claims["role"] = role.value
    return _encode_token(
        subject, "access", timedelta(minutes=settings.access_token_expire_minutes), **claims
    )


def create_refresh_token(subject: str, token_id: UUID) -> str:
    return _encode_token(
        subject,
        "refresh",
        timedelta(days=settings.refresh_token_expire_days),
        jti=token_id,
    )


def decode_token(token: str, expected_type: str | None = None) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["sub", "type", "iat", "exp", "iss", "aud", "jti"]},
        )
    except ExpiredSignatureError as error:
        raise TokenExpiredError("Token expiré.") from error
    except InvalidTokenError as error:
        raise TokenSecurityError("Token invalide.") from error
    if expected_type and payload.get("type") != expected_type:
        raise TokenSecurityError(f"Token de type {expected_type} requis.")
    return payload


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
