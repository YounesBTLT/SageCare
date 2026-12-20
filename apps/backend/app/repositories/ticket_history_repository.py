"""Piste d'audit des tickets, sans commit autonome."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload
from database.models import TicketHistory


def record_event(session: Session, ticket, actor, event_type, *, field_name=None, old_value=None, new_value=None, metadata=None, is_public=False) -> TicketHistory:
    entry = TicketHistory(ticket=ticket, actor=actor, event_type=event_type,
        field_name=field_name, old_value=old_value, new_value=new_value,
        event_metadata=metadata, is_public=is_public)
    session.add(entry)
    session.flush()
    from apps.backend.app.services import audit_service
    attachment_event = event_type.value in {"attachment_added", "attachment_deactivated"}
    action = {"attachment_added": "ATTACHMENT_UPLOADED", "attachment_deactivated": "ATTACHMENT_DELETED"}.get(event_type.value, f"TICKET_{event_type.value.upper()}")
    resource_id = (metadata or {}).get("attachment_public_id") if attachment_event else ticket.public_id
    audit_service.log_event(session, actor=actor, action=action, resource_type="attachment" if attachment_event else "ticket",
        resource_id=resource_id, description=f"{event_type.value.replace('_', ' ').capitalize()} du ticket {ticket.reference}.",
        metadata={"ticket_reference": ticket.reference, "field": field_name, "old_value": old_value, "new_value": new_value, **(metadata or {})})
    return entry


def _statement(ticket_id: int, public_only: bool, event_type=None):
    statement = select(TicketHistory).where(TicketHistory.ticket_id == ticket_id)
    if public_only: statement = statement.where(TicketHistory.is_public.is_(True))
    if event_type is not None: statement = statement.where(TicketHistory.event_type == event_type)
    return statement


def count_ticket_history(session: Session, ticket_id: int, *, public_only=False, event_type=None) -> int:
    return int(session.execute(select(func.count()).select_from(_statement(ticket_id, public_only, event_type).subquery())).scalar_one())


def list_ticket_history(session: Session, ticket_id: int, *, offset: int, limit: int, public_only=False, event_type=None, sort_order="asc") -> list[TicketHistory]:
    statement = _statement(ticket_id, public_only, event_type).options(selectinload(TicketHistory.actor))
    ordering = TicketHistory.created_at.asc() if sort_order == "asc" else TicketHistory.created_at.desc()
    return list(session.execute(statement.order_by(ordering, TicketHistory.id.asc()).offset(offset).limit(limit)).scalars().all())
