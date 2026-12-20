"""Tests unitaires des primitives JWT et des permissions."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import jwt
import pytest

from apps.backend.app.api.dependencies import require_admin, require_technician_or_admin
from apps.backend.app.core.config import settings
from apps.backend.app.core.security import (
    TokenExpiredError,
    TokenSecurityError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_refresh_token,
)
from apps.backend.app.services.auth_service import AuthServiceError
from database.models import UserRole


def _raw_token(**overrides) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(uuid4()),
        "type": "access",
        "role": "admin",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "jti": str(uuid4()),
        **overrides,
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def test_access_and_refresh_tokens_have_expected_claims() -> None:
    subject, token_id = str(uuid4()), uuid4()
    access = decode_token(create_access_token(subject, UserRole.ADMIN), "access")
    refresh = decode_token(create_refresh_token(subject, token_id), "refresh")
    assert access["sub"] == refresh["sub"] == subject
    assert access["type"] == "access" and access["role"] == "admin"
    assert refresh["type"] == "refresh" and refresh["jti"] == str(token_id)


def test_expired_token_is_rejected() -> None:
    with pytest.raises(TokenExpiredError):
        decode_token(_raw_token(exp=datetime.now(UTC) - timedelta(seconds=1)))


def test_wrong_signature_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "x", "type": "access", "iat": 1, "exp": 9999999999,
         "iss": settings.jwt_issuer, "aud": settings.jwt_audience, "jti": "x"},
        "another-secret-with-at-least-32-characters",
        algorithm="HS256",
    )
    with pytest.raises(TokenSecurityError):
        decode_token(token)


@pytest.mark.parametrize(
    ("overrides", "expected_type"),
    [
        ({"type": "refresh"}, "access"),
        ({"iss": "wrong-issuer"}, None),
        ({"aud": "wrong-audience"}, None),
    ],
)
def test_wrong_type_issuer_or_audience_is_rejected(overrides, expected_type) -> None:
    with pytest.raises(TokenSecurityError):
        decode_token(_raw_token(**overrides), expected_type)


def test_refresh_hash_is_stable_and_does_not_expose_token() -> None:
    token = "a-refresh-token"
    digest = hash_refresh_token(token)
    assert digest == hash_refresh_token(token)
    assert token not in digest and len(digest) == 64


@pytest.mark.parametrize(
    ("dependency", "role", "allowed"),
    [
        (require_admin, UserRole.CLIENT, False),
        (require_admin, UserRole.TECHNICIAN, False),
        (require_admin, UserRole.ADMIN, True),
        (require_technician_or_admin, UserRole.TECHNICIAN, True),
    ],
)
def test_role_permissions(dependency, role, allowed) -> None:
    user = SimpleNamespace(role=role)
    if allowed:
        assert dependency(user) is user
    else:
        with pytest.raises(AuthServiceError) as error:
            dependency(user)
        assert error.value.status_code == 403
