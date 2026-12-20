"""Tests unitaires de l'authentification sans connexion PostgreSQL."""

from types import SimpleNamespace

import pytest

from apps.backend.app.core.security import hash_password
from apps.backend.app.services import auth_service
from apps.backend.app.services.auth_service import AuthServiceError


class SessionStub:
    def flush(self) -> None:
        pass


def test_authenticate_user_success(monkeypatch) -> None:
    user = SimpleNamespace(
        password_hash=hash_password("StrongPass123"), is_active=True, last_login_at=None
    )
    monkeypatch.setattr(auth_service.user_repository, "get_by_email", lambda *_: user)
    assert auth_service.authenticate_user(SessionStub(), " ADMIN@Example.test ", "StrongPass123") is user
    assert user.last_login_at is not None


@pytest.mark.parametrize("known_user", [True, False])
def test_authenticate_user_uses_same_error_for_unknown_email_and_wrong_password(
    monkeypatch, known_user
) -> None:
    user = (
        SimpleNamespace(
            password_hash=hash_password("StrongPass123"), is_active=True, last_login_at=None
        )
        if known_user
        else None
    )
    monkeypatch.setattr(auth_service.user_repository, "get_by_email", lambda *_: user)
    with pytest.raises(AuthServiceError) as error:
        auth_service.authenticate_user(SessionStub(), "nobody@example.test", "WrongPass999")
    assert error.value.code == "INVALID_CREDENTIALS"
    assert error.value.message == "Email ou mot de passe incorrect"


def test_inactive_user_is_refused(monkeypatch) -> None:
    user = SimpleNamespace(
        password_hash=hash_password("StrongPass123"), is_active=False, last_login_at=None
    )
    monkeypatch.setattr(auth_service.user_repository, "get_by_email", lambda *_: user)
    with pytest.raises(AuthServiceError) as error:
        auth_service.authenticate_user(SessionStub(), "inactive@example.test", "StrongPass123")
    assert error.value.code == "USER_INACTIVE"
    assert error.value.status_code == 403
