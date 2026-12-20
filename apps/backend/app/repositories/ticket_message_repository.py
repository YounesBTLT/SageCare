"""Persistance des messages de tickets."""

from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from database.models import TicketMessage, TicketMessageType


def create_message(session: Session, **values) -> TicketMessage:
    message = TicketMessage(**values)
    session.add(message)
    session.flush()
    return message


def get_by_public_id(session: Session, ticket_id: int, public_id: UUID) -> TicketMessage | None:
    return session.execute(select(TicketMessage).options(selectinload(TicketMessage.author)).where(TicketMessage.ticket_id == ticket_id, TicketMessage.public_id == public_id)).scalar_one_or_none()


def _statement(ticket_id: int, public_only: bool, message_type=None):
    statement = select(TicketMessage).where(TicketMessage.ticket_id == ticket_id)
    if public_only: statement = statement.where(TicketMessage.message_type == TicketMessageType.PUBLIC)
    elif message_type is not None: statement = statement.where(TicketMessage.message_type == message_type)
    return statement


def count_ticket_messages(session: Session, ticket_id: int, *, public_only=False, message_type=None) -> int:
    statement = select(func.count()).select_from(_statement(ticket_id, public_only, message_type).subquery())
    return int(session.execute(statement).scalar_one())


def list_ticket_messages(session: Session, ticket_id: int, *, offset: int, limit: int, public_only=False, message_type=None, sort_order="asc") -> list[TicketMessage]:
    statement = _statement(ticket_id, public_only, message_type).options(selectinload(TicketMessage.author))
    ordering = TicketMessage.created_at.asc() if sort_order == "asc" else TicketMessage.created_at.desc()
    return list(session.execute(statement.order_by(ordering, TicketMessage.id.asc()).offset(offset).limit(limit)).scalars().all())
