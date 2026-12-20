"""Règles métier et autorisations des tickets."""

import logging
from datetime import UTC, datetime
from math import ceil
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from apps.backend.app.repositories import ticket_history_repository, ticket_repository, user_repository
from apps.backend.app.schemas.ticket import TicketListResponse
from database.models import Ticket, TicketHistoryEventType, TicketPriority, TicketStatus, User, UserRole
from database.models.ticket import ticket_reference_sequence

LOGGER = logging.getLogger("sagecare.tickets")


class TicketServiceError(ValueError):
    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code, self.message, self.status_code = code, message, status_code


TRANSITIONS = {
    UserRole.CLIENT: {
        TicketStatus.OPEN: {TicketStatus.CANCELLED},
        TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
    },
    UserRole.TECHNICIAN: {
        TicketStatus.OPEN: {TicketStatus.IN_PROGRESS},
        TicketStatus.IN_PROGRESS: {TicketStatus.WAITING_CLIENT, TicketStatus.RESOLVED, TicketStatus.CANCELLED},
        TicketStatus.WAITING_CLIENT: {TicketStatus.IN_PROGRESS},
        TicketStatus.RESOLVED: {TicketStatus.IN_PROGRESS, TicketStatus.CLOSED},
    },
    UserRole.ADMIN: {
        TicketStatus.OPEN: {TicketStatus.IN_PROGRESS, TicketStatus.CANCELLED},
        TicketStatus.IN_PROGRESS: {TicketStatus.WAITING_CLIENT, TicketStatus.RESOLVED, TicketStatus.CANCELLED},
        TicketStatus.WAITING_CLIENT: {TicketStatus.IN_PROGRESS, TicketStatus.CANCELLED},
        TicketStatus.RESOLVED: {TicketStatus.IN_PROGRESS, TicketStatus.CLOSED},
    },
}


def can_transition_ticket_status(current_status, target_status, actor_role) -> bool:
    return target_status in TRANSITIONS.get(actor_role, {}).get(current_status, set())


def generate_reference(session: Session, now: datetime | None = None) -> str:
    sequence_value = session.execute(select(ticket_reference_sequence.next_value())).scalar_one()
    return f"TCK-{(now or datetime.now(UTC)).year}-{sequence_value:06d}"


def _get(session: Session, public_id: UUID, *, lock=False) -> Ticket:
    ticket = ticket_repository.get_by_public_id(session, public_id, for_update=lock)
    if ticket is None:
        raise TicketServiceError("TICKET_NOT_FOUND", "Ticket introuvable", 404)
    return ticket


def _can_read(ticket: Ticket, actor: User) -> bool:
    if actor.role == UserRole.ADMIN: return True
    if actor.role == UserRole.CLIENT: return ticket.client_id == actor.id
    return ticket.assigned_technician_id in (None, actor.id)


def _require_read(ticket: Ticket, actor: User) -> None:
    if not _can_read(ticket, actor):
        LOGGER.warning("Accès ticket refusé ticket=%s user=%s", ticket.public_id, actor.public_id)
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Accès au ticket refusé", 403)


def create_ticket(session: Session, actor: User, values: dict) -> Ticket:
    if actor.role != UserRole.CLIENT:
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Seul un client peut créer un ticket", 403)
    safe_values = {key: value for key, value in values.items() if key != "priority"}
    ticket = ticket_repository.create(
        session,
        reference=generate_reference(session),
        client=actor,
        priority=TicketPriority.MEDIUM,
        **safe_values,
    )
    ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.CREATED, is_public=True)
    from apps.backend.app.services import notification_service
    from database.models import NotificationType
    notification_service.create_notification(session, actor, NotificationType.TICKET_CREATED, "Ticket créé", f"Le ticket {ticket.reference} a été créé.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id, allow_self=True)
    admins = user_repository.list_active_by_role(session, UserRole.ADMIN)
    notification_service.create_notifications_for_users(session, admins, notification_type=NotificationType.TICKET_CREATED, title="Nouveau ticket non affecté", message=f"Le ticket {ticket.reference} attend une affectation.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    if ticket.priority == TicketPriority.CRITICAL:
        notification_service.create_notifications_for_users(session, admins, notification_type=NotificationType.CRITICAL_TICKET, title="Ticket critique", message=f"Le ticket {ticket.reference} est critique.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    session.commit()
    LOGGER.info("Ticket créé ticket=%s reference=%s user=%s", ticket.public_id, ticket.reference, actor.public_id)
    return ticket


def get_ticket(session: Session, public_id: UUID, actor: User) -> Ticket:
    ticket = _get(session, public_id)
    _require_read(ticket, actor)
    return ticket


def list_tickets(session: Session, actor: User, *, page=1, page_size=20, status=None,
                 priority=None, product=None, assigned=None, client_public_id=None,
                 technician_public_id=None, search=None, sort_by="created_at", sort_order="desc"):
    scope = None
    filters = dict(status=status, priority=priority, product=product, assigned=assigned, search=search)
    if actor.role == UserRole.CLIENT:
        filters["client_id"] = actor.id
    elif actor.role == UserRole.TECHNICIAN:
        scope = or_(Ticket.assigned_technician_id == actor.id, Ticket.assigned_technician_id.is_(None))
    else:
        if client_public_id:
            user = user_repository.get_by_public_id(session, client_public_id)
            filters["client_id"] = user.id if user else -1
        if technician_public_id:
            user = user_repository.get_by_public_id(session, technician_public_id)
            filters["technician_id"] = user.id if user else -1
    total = ticket_repository.count(session, scope=scope, **filters)
    items = ticket_repository.list_tickets(session, offset=(page - 1) * page_size, limit=page_size,
        sort_by=sort_by, sort_order=sort_order, scope=scope, **filters)
    return TicketListResponse(items=items, page=page, page_size=page_size, total=total,
                              total_pages=ceil(total / page_size) if total else 0)


def update_ticket(session: Session, public_id: UUID, actor: User, changes: dict) -> Ticket:
    ticket = _get(session, public_id, lock=True)
    _require_read(ticket, actor)
    if actor.role == UserRole.CLIENT:
        if ticket.status != TicketStatus.OPEN or ticket.assigned_technician_id is not None:
            raise TicketServiceError("TICKET_CANNOT_BE_EDITED", "Ce ticket ne peut plus être modifié", 409)
        allowed = {"title", "description", "category", "product"}
    elif actor.role == UserRole.TECHNICIAN:
        if ticket.assigned_technician_id != actor.id:
            raise TicketServiceError("TICKET_ACCESS_DENIED", "Ticket non affecté à ce technicien", 403)
        allowed = {"priority", "resolution_summary"}
    else:
        allowed = {"title", "description", "category", "product", "priority", "resolution_summary"}
    if set(changes) - allowed:
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Modification non autorisée", 403)
    ticket_repository.update(session, ticket, **changes)
    ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.UPDATED,
        metadata={"fields": sorted(changes)}, is_public=False)
    session.commit()
    return ticket


def assign_ticket(session: Session, public_id: UUID, actor: User, technician_public_id: UUID) -> Ticket:
    if actor.role != UserRole.ADMIN:
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Affectation réservée à l'administrateur", 403)
    ticket = _get(session, public_id, lock=True)
    technician = user_repository.get_by_public_id(session, technician_public_id)
    if technician is None: raise TicketServiceError("TECHNICIAN_NOT_FOUND", "Technicien introuvable", 404)
    if technician.role != UserRole.TECHNICIAN or not technician.is_active:
        raise TicketServiceError("INVALID_TECHNICIAN_ROLE", "Utilisateur technicien actif requis")
    previous = ticket.assigned_technician
    ticket_repository.update(session, ticket, assigned_technician=technician)
    event = TicketHistoryEventType.REASSIGNED if previous else TicketHistoryEventType.ASSIGNED
    ticket_history_repository.record_event(session, ticket, actor, event,
        field_name="assigned_technician", old_value=str(previous.public_id) if previous else None,
        new_value=str(technician.public_id), is_public=previous is None)
    from apps.backend.app.services import notification_service
    from database.models import NotificationType
    kind = NotificationType.TICKET_REASSIGNED if previous else NotificationType.TICKET_ASSIGNED
    title = "Ticket réaffecté" if previous else "Ticket affecté"
    notification_service.create_notifications_for_users(session, [technician, ticket.client], notification_type=kind, title=title, message=f"Le ticket {ticket.reference} a été affecté.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    if previous and previous.id != technician.id:
        notification_service.create_notification(session, previous, NotificationType.TICKET_REASSIGNED, "Ticket réaffecté", f"Le ticket {ticket.reference} ne vous est plus affecté.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    session.commit()
    LOGGER.info("Ticket affecté ticket=%s technician=%s actor=%s", ticket.public_id, technician.public_id, actor.public_id)
    return ticket


def take_ticket(session: Session, public_id: UUID, actor: User) -> Ticket:
    if actor.role != UserRole.TECHNICIAN:
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Technicien requis", 403)
    ticket = _get(session, public_id, lock=True)
    if ticket.assigned_technician_id is not None:
        raise TicketServiceError("TICKET_ALREADY_ASSIGNED", "Ticket déjà affecté", 409)
    ticket_repository.update(session, ticket, assigned_technician=actor)
    ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.ASSIGNED,
        field_name="assigned_technician", new_value=str(actor.public_id), is_public=True)
    from apps.backend.app.services import notification_service
    from database.models import NotificationType
    notification_service.create_notification(session, ticket.client, NotificationType.TICKET_ASSIGNED, "Ticket affecté", f"Le ticket {ticket.reference} a été pris en charge.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    session.commit()
    return ticket


def change_status(session: Session, public_id: UUID, actor: User, target: TicketStatus, resolution_summary=None) -> Ticket:
    ticket = _get(session, public_id, lock=True)
    _require_read(ticket, actor)
    if actor.role == UserRole.TECHNICIAN and ticket.assigned_technician_id != actor.id:
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Prise en charge requise", 403)
    if not can_transition_ticket_status(ticket.status, target, actor.role):
        raise TicketServiceError("INVALID_STATUS_TRANSITION", f"Transition {ticket.status.value} vers {target.value} interdite", 409)
    if target == TicketStatus.RESOLVED and not (resolution_summary or ticket.resolution_summary):
        raise TicketServiceError("RESOLUTION_REQUIRED", "Un résumé de résolution est requis", 422)
    old_status = ticket.status
    now = datetime.now(UTC)
    changes = {"status": target}
    if resolution_summary: changes["resolution_summary"] = resolution_summary.strip()
    if target == TicketStatus.RESOLVED: changes["resolved_at"] = now
    if target == TicketStatus.CLOSED: changes["closed_at"] = now
    if target == TicketStatus.IN_PROGRESS and ticket.status == TicketStatus.RESOLVED:
        changes.update(resolved_at=None, closed_at=None)
    ticket_repository.update(session, ticket, **changes)
    ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.STATUS_CHANGED,
        field_name="status", old_value=old_status.value, new_value=target.value, is_public=True)
    special_events = {
        TicketStatus.RESOLVED: TicketHistoryEventType.RESOLVED,
        TicketStatus.CLOSED: TicketHistoryEventType.CLOSED,
        TicketStatus.CANCELLED: TicketHistoryEventType.CANCELLED,
    }
    special = TicketHistoryEventType.REOPENED if old_status == TicketStatus.RESOLVED and target == TicketStatus.IN_PROGRESS else special_events.get(target)
    if special:
        ticket_history_repository.record_event(session, ticket, actor, special, is_public=True)
    from apps.backend.app.services import notification_service
    from database.models import NotificationType
    types = {TicketStatus.RESOLVED: NotificationType.TICKET_RESOLVED, TicketStatus.CLOSED: NotificationType.TICKET_CLOSED}
    kind = NotificationType.TICKET_REOPENED if old_status == TicketStatus.RESOLVED and target == TicketStatus.IN_PROGRESS else types.get(target, NotificationType.TICKET_STATUS_CHANGED)
    labels = {NotificationType.TICKET_RESOLVED: "Ticket résolu", NotificationType.TICKET_CLOSED: "Ticket fermé", NotificationType.TICKET_REOPENED: "Ticket réouvert"}
    recipients = [ticket.client, ticket.assigned_technician]
    if kind == NotificationType.TICKET_REOPENED:
        recipients += user_repository.list_active_by_role(session, UserRole.ADMIN)
    notification_service.create_notifications_for_users(session, recipients, notification_type=kind, title=labels.get(kind, "Statut du ticket modifié"), message=f"Le ticket {ticket.reference} est maintenant {target.value}.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    session.commit()
    LOGGER.info("Statut ticket modifié ticket=%s status=%s actor=%s", ticket.public_id, target.value, actor.public_id)
    return ticket


def change_priority(session: Session, public_id: UUID, actor: User, priority: TicketPriority) -> Ticket:
    ticket = _get(session, public_id, lock=True)
    if actor.role == UserRole.TECHNICIAN and ticket.assigned_technician_id != actor.id:
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Ticket non affecté à ce technicien", 403)
    if actor.role not in (UserRole.TECHNICIAN, UserRole.ADMIN):
        raise TicketServiceError("TICKET_ACCESS_DENIED", "Modification de priorité interdite", 403)
    old_priority = ticket.priority
    ticket_repository.update(session, ticket, priority=priority)
    ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.PRIORITY_CHANGED,
        field_name="priority", old_value=old_priority.value, new_value=priority.value, is_public=False)
    if priority == TicketPriority.CRITICAL and old_priority != TicketPriority.CRITICAL:
        from apps.backend.app.services import notification_service
        from database.models import NotificationType
        notification_service.create_notifications_for_users(session, user_repository.list_active_by_role(session, UserRole.ADMIN), notification_type=NotificationType.CRITICAL_TICKET, title="Ticket critique", message=f"Le ticket {ticket.reference} est passé en priorité critique.", actor=actor, ticket=ticket, entity_type="ticket", entity_public_id=ticket.public_id)
    session.commit()
    return ticket
