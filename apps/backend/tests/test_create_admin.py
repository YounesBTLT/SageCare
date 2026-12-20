"""Tests du point d'entrée CLI administrateur sans écrire en base."""

from argparse import Namespace
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

from database.scripts import create_admin


class FakeSessionLocal:
    @staticmethod
    def begin():
        return nullcontext(object())


def test_create_admin_success_is_safe(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        create_admin,
        "parse_args",
        lambda: Namespace(
            email="Admin@SageCare.Example.com", first_name="Admin", last_name="SageCare"
        ),
    )
    monkeypatch.setattr(create_admin, "read_password", lambda: "StrongPass123")
    monkeypatch.setattr(create_admin, "SessionLocal", FakeSessionLocal)
    monkeypatch.setattr(
        create_admin,
        "create_user",
        lambda *_args, **_kwargs: SimpleNamespace(
            public_id=uuid4(), email="admin@sagecare.example.com"
        ),
    )
    assert create_admin.main() == 0
    output = capsys.readouterr().out
    assert "admin@sagecare.example.com" in output
    assert "StrongPass123" not in output
    assert "hash" not in output.lower()


def test_create_admin_duplicate_is_idempotent(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        create_admin,
        "parse_args",
        lambda: Namespace(
            email="admin@sagecare.example.com", first_name="Admin", last_name="SageCare"
        ),
    )
    monkeypatch.setattr(create_admin, "read_password", lambda: "StrongPass123")
    monkeypatch.setattr(create_admin, "SessionLocal", FakeSessionLocal)

    def duplicate(*_args, **_kwargs):
        raise create_admin.EmailAlreadyExistsError("duplicate")

    monkeypatch.setattr(create_admin, "create_user", duplicate)
    assert create_admin.main() == 2
    assert "existe déjà" in capsys.readouterr().err
