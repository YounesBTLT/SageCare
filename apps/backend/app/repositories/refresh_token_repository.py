"""Persistance des empreintes de refresh tokens."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from database.models import RefreshToken


def create(session: Session, **values) -> RefreshToken:
    record = RefreshToken(**values)
    session.add(record)
    session.flush()
    return record


def get_by_token_id(
    session: Session, token_id: UUID, *, for_update: bool = False
) -> RefreshToken | None:
    statement = select(RefreshToken).where(RefreshToken.token_id == token_id)
    if for_update:
        statement = statement.with_for_update()
    return session.execute(statement).scalar_one_or_none()


def get_by_token_hash(session: Session, token_hash: str) -> RefreshToken | None:
    return session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()


def revoke(session: Session, record: RefreshToken) -> None:
    if record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        session.flush()


def revoke_all_for_user(session: Session, user_id: int) -> int:
    result = session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    return int(result.rowcount or 0)


def delete_expired(session: Session) -> int:
    result = session.execute(
        delete(RefreshToken).where(RefreshToken.expires_at < datetime.now(UTC))
    )
    return int(result.rowcount or 0)
