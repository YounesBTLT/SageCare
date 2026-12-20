"""Consultation filtrée de la piste d'audit."""

from math import ceil
from apps.backend.app.repositories import ticket_history_repository
from apps.backend.app.schemas.ticket_history import TicketHistoryListResponse, TicketHistoryRead, TicketPublicHistoryRead
from apps.backend.app.services import ticket_service
from database.models import UserRole


def list_history(session, ticket_public_id, actor, *, page=1, page_size=20, event_type=None, public_only=None, sort_order="asc"):
    ticket = ticket_service._get(session, ticket_public_id)
    ticket_service._require_read(ticket, actor)
    client_view = actor.role == UserRole.CLIENT
    effective_public_only = True if client_view else bool(public_only)
    total = ticket_history_repository.count_ticket_history(session, ticket.id, public_only=effective_public_only, event_type=event_type)
    entries = ticket_history_repository.list_ticket_history(session, ticket.id, offset=(page-1)*page_size,
        limit=page_size, public_only=effective_public_only, event_type=event_type, sort_order=sort_order)
    schema = TicketPublicHistoryRead if client_view else TicketHistoryRead
    items = [schema.model_validate(entry) for entry in entries]
    return TicketHistoryListResponse(items=items, page=page, page_size=page_size,
        total=total, total_pages=ceil(total/page_size) if total else 0)
