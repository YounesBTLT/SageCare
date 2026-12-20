"""Messages publics et notes internes des tickets."""

import logging
from math import ceil
from uuid import UUID
from sqlalchemy.orm import Session
from apps.backend.app.repositories import ticket_history_repository, ticket_message_repository, user_repository
from apps.backend.app.schemas.ticket_message import TicketMessageListResponse
from apps.backend.app.services import ticket_service
from apps.backend.app.services.ticket_service import TicketServiceError
from database.models import NotificationType, TicketHistoryEventType, TicketMessageType, TicketStatus, UserRole

LOGGER = logging.getLogger("sagecare.ticket_messages")


class TicketMessageServiceError(TicketServiceError):
    pass


def _ticket(session, ticket_public_id, actor):
    ticket = ticket_service._get(session, ticket_public_id, lock=True)
    ticket_service._require_read(ticket, actor)
    return ticket


def create_message(session: Session, ticket_public_id: UUID, actor, content: str, message_type: TicketMessageType):
    ticket = _ticket(session, ticket_public_id, actor)
    if ticket.status == TicketStatus.CLOSED:
        raise TicketMessageServiceError("TICKET_CLOSED", "Impossible d'écrire dans un ticket fermé", 409)
    if ticket.status == TicketStatus.CANCELLED:
        raise TicketMessageServiceError("TICKET_CANCELLED", "Impossible d'écrire dans un ticket annulé", 409)
    if message_type == TicketMessageType.SYSTEM:
        raise TicketMessageServiceError("INVALID_MESSAGE_TYPE", "Le type system est réservé au backend", 403)
    if actor.role == UserRole.CLIENT and message_type != TicketMessageType.PUBLIC:
        raise TicketMessageServiceError("INVALID_MESSAGE_TYPE", "Le client peut uniquement envoyer un message public", 403)
    clean = content.strip()
    if not clean: raise TicketMessageServiceError("EMPTY_MESSAGE", "Message vide", 422)
    if len(clean) > 10000: raise TicketMessageServiceError("MESSAGE_TOO_LONG", "Message trop long", 422)
    message = ticket_message_repository.create_message(session, ticket=ticket, author=actor, content=clean, message_type=message_type)
    event = TicketHistoryEventType.MESSAGE_ADDED if message_type == TicketMessageType.PUBLIC else TicketHistoryEventType.INTERNAL_NOTE_ADDED
    ticket_history_repository.record_event(session, ticket, actor, event, is_public=message_type == TicketMessageType.PUBLIC)
    if actor.role == UserRole.CLIENT and ticket.status == TicketStatus.WAITING_CLIENT:
        old = ticket.status
        ticket.status = TicketStatus.IN_PROGRESS
        ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.STATUS_CHANGED,
            field_name="status", old_value=old.value, new_value=TicketStatus.IN_PROGRESS.value, is_public=True)
    from apps.backend.app.services import notification_service
    if message_type == TicketMessageType.PUBLIC:
        recipients = ([ticket.assigned_technician] if actor.role == UserRole.CLIENT and ticket.assigned_technician else
                      user_repository.list_active_by_role(session, UserRole.ADMIN) if actor.role == UserRole.CLIENT else [ticket.client])
        notification_service.create_notifications_for_users(session, recipients, notification_type=NotificationType.TICKET_MESSAGE_RECEIVED, title="Nouvelle réponse", message=f"Une nouvelle réponse a été ajoutée au ticket {ticket.reference}.", actor=actor, ticket=ticket, entity_type="message", entity_public_id=message.public_id)
    else:
        recipients = [ticket.assigned_technician] + user_repository.list_active_by_role(session, UserRole.ADMIN)
        notification_service.create_notifications_for_users(session, recipients, notification_type=NotificationType.TICKET_INTERNAL_EVENT, title="Nouvelle note interne", message=f"Une note interne a été ajoutée au ticket {ticket.reference}.", actor=actor, ticket=ticket, entity_type="message", entity_public_id=message.public_id)
    session.commit()
    LOGGER.info("Message créé ticket=%s message=%s user=%s type=%s", ticket.public_id, message.public_id, actor.public_id, message_type.value)
    return message


def list_messages(session, ticket_public_id, actor, *, page=1, page_size=20, message_type=None, sort_order="asc"):
    ticket = _ticket(session, ticket_public_id, actor)
    public_only = actor.role == UserRole.CLIENT
    if public_only and message_type not in (None, TicketMessageType.PUBLIC):
        raise TicketMessageServiceError("MESSAGE_ACCESS_DENIED", "Type de message interdit", 403)
    total = ticket_message_repository.count_ticket_messages(session, ticket.id, public_only=public_only, message_type=message_type)
    items = ticket_message_repository.list_ticket_messages(session, ticket.id, offset=(page-1)*page_size, limit=page_size, public_only=public_only, message_type=message_type, sort_order=sort_order)
    return TicketMessageListResponse(items=items, page=page, page_size=page_size, total=total, total_pages=ceil(total/page_size) if total else 0)


def get_message(session, ticket_public_id, message_public_id, actor):
    ticket = _ticket(session, ticket_public_id, actor)
    message = ticket_message_repository.get_by_public_id(session, ticket.id, message_public_id)
    if message is None: raise TicketMessageServiceError("MESSAGE_NOT_FOUND", "Message introuvable", 404)
    if actor.role == UserRole.CLIENT and message.message_type != TicketMessageType.PUBLIC:
        raise TicketMessageServiceError("MESSAGE_NOT_FOUND", "Message introuvable", 404)
    return message
