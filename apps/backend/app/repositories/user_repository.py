"""Accès SQLAlchemy 2.x à la table users."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from database.models import User, UserRole


def list_active_by_role(session: Session, role: UserRole) -> list[User]:
    return list(session.execute(select(User).where(User.role == role, User.is_active.is_(True))).scalars().all())


def get_by_public_id(session: Session, public_id: UUID) -> User | None:
    return session.execute(
        select(User).where(User.public_id == public_id)
    ).scalar_one_or_none()


def get_by_email(session: Session, email: str) -> User | None:
    return session.execute(select(User).where(User.email == email)).scalar_one_or_none()


def email_exists(session: Session, email: str) -> bool:
    return bool(
        session.execute(
            select(func.count()).select_from(User).where(User.email == email)
        ).scalar_one()
    )


def _filtered(statement, *, role=None, is_active=None, search=None):
    if role is not None:
        statement = statement.where(User.role == role)
    if is_active is not None:
        statement = statement.where(User.is_active.is_(is_active))
    if search and search.strip():
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        statement = statement.where(or_(User.first_name.ilike(pattern, escape="\\"), User.last_name.ilike(pattern, escape="\\"), User.email.ilike(pattern, escape="\\")))
    return statement


def count_users(session: Session, **filters) -> int:
    statement = _filtered(select(func.count()).select_from(User), **filters)
    return int(session.execute(statement).scalar_one())


def list_users(session: Session, *, offset: int, limit: int, sort_by="created_at", sort_order="desc", **filters) -> list[User]:
    statement = _filtered(select(User), **filters)
    columns = {"created_at": User.created_at, "updated_at": User.updated_at, "email": User.email, "last_name": User.last_name}
    column = columns[sort_by]
    statement = statement.order_by(column.desc() if sort_order == "desc" else column.asc(), User.id.desc()).offset(offset).limit(limit)
    return list(session.execute(statement).scalars().all())


def count_active_admins(session: Session) -> int:
    return int(session.execute(select(func.count()).select_from(User).where(User.role == UserRole.ADMIN, User.is_active.is_(True))).scalar_one())


def create_user(session: Session, **values: Any) -> User:
    user = User(**values)
    session.add(user)
    session.flush()
    session.refresh(user)
    return user


def update_user(session: Session, user: User, **changes: Any) -> User:
    for field, value in changes.items():
        setattr(user, field, value)
    session.flush()
    session.refresh(user)
    return user
