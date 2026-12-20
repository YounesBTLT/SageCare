"""Dépendances FastAPI partagées."""

from __future__ import annotations

import logging
from collections.abc import Callable, Generator
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from apps.backend.app.core.config import settings as _settings  # noqa: F401
from apps.backend.app.core.security import TokenExpiredError, TokenSecurityError, decode_token
from apps.backend.app.repositories import user_repository
from apps.backend.app.services.auth_service import AuthServiceError
from database.models import User, UserRole
from database.session import SessionLocal


LOGGER = logging.getLogger("sagecare.auth")

def get_db() -> Generator[Session, None, None]:
    """Fournit une session transactionnelle et garantit sa fermeture."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


bearer_scheme = HTTPBearer(auto_error=False, scheme_name="BearerAuth")


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None:
        raise AuthServiceError("ACCESS_TOKEN_REQUIRED", "Access token requis")
    try:
        payload = decode_token(credentials.credentials, "access")
        public_id = UUID(payload["sub"])
    except TokenExpiredError as error:
        LOGGER.warning("Access token expiré")
        raise AuthServiceError("TOKEN_EXPIRED", "Access token expiré") from error
    except (TokenSecurityError, ValueError) as error:
        LOGGER.warning("Access token invalide")
        raise AuthServiceError("TOKEN_INVALID", "Access token invalide") from error
    user = user_repository.get_by_public_id(db, public_id)
    if user is None:
        raise AuthServiceError("USER_NOT_FOUND", "Utilisateur introuvable")
    if not user.is_active:
        raise AuthServiceError("USER_INACTIVE", "Compte utilisateur inactif", 403)
    return user


get_current_active_user = get_current_user


def require_roles(*roles: UserRole) -> Callable:
    def dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in roles:
            LOGGER.warning(
                "Accès interdit public_id=%s role=%s",
                getattr(user, "public_id", "unknown"),
                user.role.value,
            )
            raise AuthServiceError("INSUFFICIENT_ROLE", "Rôle insuffisant", 403)
        return user

    return dependency


require_admin = require_roles(UserRole.ADMIN)
require_technician_or_admin = require_roles(UserRole.TECHNICIAN, UserRole.ADMIN)
