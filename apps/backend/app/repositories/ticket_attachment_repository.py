"""Persistance des métadonnées de pièces jointes."""

from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from database.models import AttachmentVisibility, TicketAttachment


def create_attachment(session: Session, **values) -> TicketAttachment:
    item = TicketAttachment(**values); session.add(item); session.flush(); return item


def get_by_public_id(session: Session, ticket_id: int, public_id: UUID, *, active_only=True):
    statement = select(TicketAttachment).options(selectinload(TicketAttachment.uploaded_by), selectinload(TicketAttachment.message)).where(TicketAttachment.ticket_id == ticket_id, TicketAttachment.public_id == public_id)
    if active_only: statement = statement.where(TicketAttachment.is_active.is_(True))
    return session.execute(statement).scalar_one_or_none()


def _statement(ticket_id, public_only=False, visibility=None, message_id=None, active_only=True):
    statement = select(TicketAttachment).where(TicketAttachment.ticket_id == ticket_id)
    if active_only: statement = statement.where(TicketAttachment.is_active.is_(True))
    if public_only: statement = statement.where(TicketAttachment.visibility == AttachmentVisibility.PUBLIC)
    elif visibility is not None: statement = statement.where(TicketAttachment.visibility == visibility)
    if message_id is not None: statement = statement.where(TicketAttachment.message_id == message_id)
    return statement


def count_ticket_attachments(session, ticket_id, **filters):
    return int(session.execute(select(func.count()).select_from(_statement(ticket_id, **filters).subquery())).scalar_one())


def count_active_attachments(session, ticket_id):
    return count_ticket_attachments(session, ticket_id)


def list_ticket_attachments(session, ticket_id, *, offset, limit, sort_order="desc", **filters):
    statement = _statement(ticket_id, **filters).options(selectinload(TicketAttachment.uploaded_by), selectinload(TicketAttachment.message))
    ordering = TicketAttachment.created_at.desc() if sort_order == "desc" else TicketAttachment.created_at.asc()
    return list(session.execute(statement.order_by(ordering, TicketAttachment.id.desc()).offset(offset).limit(limit)).scalars().all())


def deactivate_attachment(session, attachment):
    from datetime import UTC, datetime
    attachment.is_active = False; attachment.deleted_at = datetime.now(UTC); session.flush(); return attachment
