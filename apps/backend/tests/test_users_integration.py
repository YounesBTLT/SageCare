"""Tests transactionnels de la table users, annulés en fin de test."""

from __future__ import annotations

import os

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from apps.backend.app.core.security import hash_password
from database.models import User, UserRole
from database.session import engine


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("SAGECARE_RUN_DB_TESTS") != "1",
        reason="Définir SAGECARE_RUN_DB_TESTS=1 pour tester PostgreSQL réel.",
    ),
]


def test_users_roles_constraints_and_timestamps() -> None:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, expire_on_commit=False)
    try:
        for index, role in enumerate(UserRole):
            session.add(
                User(
                    email=f"transaction-{index}@example.test",
                    password_hash=hash_password("StrongPass123"),
                    first_name="Transaction",
                    last_name=role.value,
                    role=role,
                )
            )
        session.flush()
        users = session.query(User).filter(User.email.like("transaction-%")).all()
        assert {user.role for user in users} == set(UserRole)
        assert all(user.public_id and user.created_at and user.updated_at for user in users)

        savepoint = session.begin_nested()
        session.add(
            User(
                email="transaction-0@example.test",
                password_hash=hash_password("StrongPass123"),
                first_name="Duplicate",
                last_name="Email",
                role=UserRole.CLIENT,
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()
        savepoint.rollback()
    finally:
        session.close()
        transaction.rollback()
        connection.close()
