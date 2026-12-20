"""Authentification, rotation et révocation des sessions JWT."""

from __future__ import annotations

import logging
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from apps.backend.app.core.config import settings
from apps.backend.app.core.security import (
    TokenExpiredError,
    TokenSecurityError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_refresh_token,
    verify_password,
)
from apps.backend.app.repositories import refresh_token_repository, user_repository
from apps.backend.app.services.user_service import normalize_email
from apps.backend.app.services import audit_service
from database.models import User


LOGGER = logging.getLogger("sagecare.auth")


class AuthServiceError(ValueError):
    def __init__(self, code: str, message: str, status_code: int = 401) -> None:
        super().__init__(message)
        self.code, self.message, self.status_code = code, message, status_code


def authenticate_user(session: Session, email: str, password: str) -> User:
    user = user_repository.get_by_email(session, normalize_email(email))
    try:
        password_is_valid = user is not None and verify_password(
            password, user.password_hash
        )
    except (TypeError, ValueError):
        password_is_valid = False
    if not password_is_valid:
        LOGGER.warning("Échec de connexion")
        raise AuthServiceError("INVALID_CREDENTIALS", "Email ou mot de passe incorrect")
    if not user.is_active:
        raise AuthServiceError("USER_INACTIVE", "Compte utilisateur inactif", 403)
    user.last_login_at = datetime.now(UTC)
    session.flush()
    return user


def _token_pair(session: Session, user: User, ip: str | None, agent: str | None) -> dict:
    token_id = uuid4()
    refresh = create_refresh_token(str(user.public_id), token_id)
    refresh_token_repository.create(
        session,
        token_id=token_id,
        user_id=user.id,
        token_hash=hash_refresh_token(refresh),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
        created_by_ip=ip,
        user_agent=(agent or "")[:1000] or None,
    )
    return {
        "access_token": create_access_token(str(user.public_id), user.role),
        "refresh_token": refresh,
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": user,
    }


def login_user(session: Session, email: str, password: str, ip=None, agent=None) -> dict:
    try:
        user = authenticate_user(session, email, password)
    except AuthServiceError:
        audit_service.log_event(session, action="LOGIN_FAILED", resource_type="authentication", actor_email=normalize_email(email), description="Tentative de connexion échouée.", status="FAILURE", severity="WARNING", ip_address=ip)
        session.commit()
        raise
    result = _token_pair(session, user, ip, agent)
    audit_service.log_event(session, actor=user, action="LOGIN_SUCCESS", resource_type="authentication", resource_id=user.public_id, description="Connexion utilisateur réussie.", ip_address=ip)
    session.commit()
    LOGGER.info("Connexion réussie public_id=%s", user.public_id)
    return result


def _validated_refresh(session: Session, token: str):
    try:
        payload = decode_token(token, "refresh")
        token_id = UUID(payload["jti"])
    except TokenExpiredError as error:
        raise AuthServiceError("TOKEN_EXPIRED", "Refresh token expiré") from error
    except (TokenSecurityError, ValueError) as error:
        raise AuthServiceError("TOKEN_INVALID", "Refresh token invalide") from error
    record = refresh_token_repository.get_by_token_id(session, token_id, for_update=True)
    if record is None or not secrets.compare_digest(record.token_hash, hash_refresh_token(token)):
        raise AuthServiceError("TOKEN_INVALID", "Refresh token invalide")
    if record.revoked_at is not None:
        raise AuthServiceError("TOKEN_REVOKED", "Refresh token révoqué")
    if record.expires_at <= datetime.now(UTC):
        raise AuthServiceError("TOKEN_EXPIRED", "Refresh token expiré")
    return payload, record


def refresh_access_token(session: Session, token: str, ip=None, agent=None) -> dict:
    payload, record = _validated_refresh(session, token)
    user = user_repository.get_by_public_id(session, UUID(payload["sub"]))
    if user is None:
        raise AuthServiceError("USER_NOT_FOUND", "Utilisateur introuvable")
    if not user.is_active:
        raise AuthServiceError("USER_INACTIVE", "Compte utilisateur inactif", 403)
    refresh_token_repository.revoke(session, record)
    result = _token_pair(session, user, ip, agent)
    session.commit()
    LOGGER.info("Refresh avec rotation public_id=%s", user.public_id)
    return result


def logout_user(session: Session, token: str) -> None:
    try:
        _, record = _validated_refresh(session, token)
    except AuthServiceError as error:
        if error.code == "TOKEN_REVOKED":
            return
        raise
    refresh_token_repository.revoke(session, record)
    audit_service.log_event(session, actor=record.user, action="LOGOUT", resource_type="authentication", resource_id=record.user.public_id, description="Session utilisateur déconnectée.")
    session.commit()
    LOGGER.info("Session révoquée user_id=%s", record.user_id)


def logout_all_sessions(session: Session, user: User) -> int:
    count = refresh_token_repository.revoke_all_for_user(session, user.id)
    audit_service.log_event(session, actor=user, action="LOGOUT", resource_type="authentication", resource_id=user.public_id, description="Toutes les sessions utilisateur ont été déconnectées.", metadata={"revoked_sessions": count})
    session.commit()
    LOGGER.info("Toutes les sessions révoquées public_id=%s", user.public_id)
    return count
