"""Requêtes paginées du journal global."""

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import selectinload

from database.models import AuditLog


def _statement(*, actor_user_id=None, action=None, resource_type=None, severity=None, status=None, search=None, date_from=None, date_to=None):
    statement = select(AuditLog)
    if actor_user_id is not None: statement = statement.where(AuditLog.actor_user_id == actor_user_id)
    if action: statement = statement.where(AuditLog.action == action)
    if resource_type: statement = statement.where(AuditLog.resource_type == resource_type)
    if severity: statement = statement.where(AuditLog.severity == severity)
    if status: statement = statement.where(AuditLog.status == status)
    if date_from: statement = statement.where(AuditLog.created_at >= date_from)
    if date_to: statement = statement.where(AuditLog.created_at <= date_to)
    if search:
        pattern = f"%{search.strip()}%"
        statement = statement.where(or_(
            AuditLog.actor_email.ilike(pattern), AuditLog.action.ilike(pattern),
            AuditLog.resource_type.ilike(pattern), AuditLog.resource_id.ilike(pattern),
            AuditLog.description.ilike(pattern), cast(AuditLog.event_metadata, String).ilike(pattern),
        ))
    return statement


def count(session, **filters):
    return int(session.scalar(select(func.count()).select_from(_statement(**filters).subquery())) or 0)


def list_logs(session, *, offset, limit, sort_order="desc", **filters):
    ordering = AuditLog.created_at.desc() if sort_order == "desc" else AuditLog.created_at.asc()
    return list(session.scalars(_statement(**filters).options(selectinload(AuditLog.actor)).order_by(ordering, AuditLog.id.desc()).offset(offset).limit(limit)).all())


def get_by_public_id(session, public_id):
    return session.scalar(select(AuditLog).where(AuditLog.public_id == public_id).options(selectinload(AuditLog.actor)))
