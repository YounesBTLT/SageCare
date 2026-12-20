"""Tests unitaires des schémas et du service utilisateurs."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from apps.backend.app.core.security import hash_password
from apps.backend.app.schemas.user import UserCreate, UserRead
from apps.backend.app.services import user_service
from database.models import UserRole


def make_user(email: str = "user@example.com") -> SimpleNamespace:
    now = datetime.now(UTC)
    return SimpleNamespace(
        public_id=uuid4(),
        email=email,
        password_hash=hash_password("StrongPass123"),
        first_name="Test",
        last_name="User",
        role=UserRole.CLIENT,
        is_active=True,
        is_verified=False,
        last_login_at=None,
        created_at=now,
        updated_at=now,
    )


def payload(email: str = "User@Example.com") -> UserCreate:
    return UserCreate(
        email=email,
        password="StrongPass123",
        first_name="Test",
        last_name="User",
        role=UserRole.CLIENT,
    )


def test_email_is_normalized() -> None:
    assert payload().email == "user@example.com"
    assert user_service.normalize_email("  User@Example.com ") == "user@example.com"


def test_invalid_role_is_rejected() -> None:
    with pytest.raises(ValidationError):
        UserCreate(
            email="user@example.com",
            password="StrongPass123",
            first_name="Test",
            last_name="User",
            role="super-admin",
        )


def test_user_read_never_exposes_password_hash() -> None:
    serialized = UserRead.model_validate(make_user()).model_dump()
    assert "password_hash" not in serialized
    assert "password" not in serialized


def test_create_user_hashes_password(monkeypatch) -> None:
    captured = {}
    monkeypatch.setattr(user_service.repository, "email_exists", lambda *_: False)

    def create(_session, **values):
        captured.update(values)
        return make_user(values["email"])

    monkeypatch.setattr(user_service.repository, "create_user", create)
    result = user_service.create_user(object(), payload())

    assert result.email == "user@example.com"
    assert captured["password_hash"] != "StrongPass123"
    assert "password" not in captured


def test_duplicate_email_is_rejected(monkeypatch) -> None:
    monkeypatch.setattr(user_service.repository, "email_exists", lambda *_: True)
    with pytest.raises(user_service.EmailAlreadyExistsError):
        user_service.create_user(object(), payload())


def test_get_user_by_public_id(monkeypatch) -> None:
    expected = make_user()
    monkeypatch.setattr(
        user_service.repository, "get_by_public_id", lambda *_: expected
    )
    assert user_service.get_user(object(), expected.public_id) is expected


def test_user_pagination(monkeypatch) -> None:
    monkeypatch.setattr(user_service.repository, "count_users", lambda *_: 21)
    monkeypatch.setattr(
        user_service.repository, "list_users", lambda *_args, **_kwargs: [make_user()]
    )
    result = user_service.list_users(object(), page=2, page_size=10)
    assert result.page == 2
    assert result.total == 21
    assert result.total_pages == 3
