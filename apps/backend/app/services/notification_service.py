"""Règles métier des notifications internes (aucun canal externe)."""
import logging
from datetime import UTC, datetime
from math import ceil
from uuid import UUID
from sqlalchemy.orm import Session
from apps.backend.app.repositories import notification_repository, ticket_repository
from apps.backend.app.schemas.notification import NotificationListResponse
from apps.backend.app.services.ticket_service import TicketServiceError
from database.models import NotificationType, User

LOGGER = logging.getLogger("sagecare.notifications")

class NotificationServiceError(TicketServiceError): pass

def create_notification(session: Session, recipient: User, notification_type: NotificationType, title: str, message: str, actor=None, ticket=None, entity_type=None, entity_public_id=None, metadata=None, *, allow_self=False):
    if actor is not None and actor.id == recipient.id and not allow_self:
        return None
    item = notification_repository.create_notification(session, recipient=recipient, actor=actor,
        notification_type=notification_type, title=title, message=message, ticket=ticket,
        entity_type=entity_type, entity_public_id=entity_public_id, event_metadata=metadata)
    LOGGER.info("Notification créée notification=%s recipient=%s ticket=%s type=%s", item.public_id, recipient.public_id, getattr(ticket, "public_id", None), notification_type.value)
    return item

def create_notifications_for_users(session, recipients, **kwargs):
    unique = {user.id: user for user in recipients if user is not None}
    return [item for user in unique.values() if (item := create_notification(session, user, **kwargs)) is not None]

def _get(session, public_id, user):
    item = notification_repository.get_by_public_id(session, public_id, user.id)
    if item is None:
        LOGGER.warning("Accès notification refusé notification=%s recipient=%s", public_id, user.public_id)
        raise NotificationServiceError("NOTIFICATION_NOT_FOUND", "Notification introuvable", 404)
    return item

def list_notifications(session, user, *, page=1, page_size=20, is_read=None, notification_type=None, ticket_public_id=None, include_archived=False, sort_order="desc"):
    ticket_id = None
    if ticket_public_id:
        ticket = ticket_repository.get_by_public_id(session, ticket_public_id)
        ticket_id = ticket.id if ticket else -1
    filters = dict(is_read=is_read, notification_type=notification_type, ticket_id=ticket_id, include_archived=include_archived)
    total = notification_repository.count_user_notifications(session, user.id, **filters)
    items = notification_repository.list_user_notifications(session, user.id, offset=(page-1)*page_size, limit=page_size, sort_order=sort_order, **filters)
    return NotificationListResponse(items=items, page=page, page_size=page_size, total=total, total_pages=ceil(total/page_size) if total else 0, unread_count=notification_repository.count_unread_notifications(session, user.id))

def get_notification(session, public_id, user): return _get(session, public_id, user)

def get_counts(session, user):
    return {"unread_count": notification_repository.count_unread_notifications(session, user.id), "total_count": notification_repository.count_user_notifications(session, user.id, include_archived=False)}

def mark_as_read(session, public_id, user):
    item = _get(session, public_id, user)
    if not item.is_read: item.is_read = True; item.read_at = datetime.now(UTC); session.commit()
    LOGGER.info("Notification lue notification=%s recipient=%s", item.public_id, user.public_id); return item

def mark_all_as_read(session, user):
    count = notification_repository.mark_all_as_read(session, user.id, datetime.now(UTC)); session.commit()
    LOGGER.info("Notifications toutes lues recipient=%s count=%s", user.public_id, count); return count

def archive_notification(session, public_id, user):
    item = _get(session, public_id, user)
    if item.is_archived: raise NotificationServiceError("NOTIFICATION_ALREADY_ARCHIVED", "Notification déjà archivée", 409)
    item.is_archived = True; item.archived_at = datetime.now(UTC); session.commit()
    LOGGER.info("Notification archivée notification=%s recipient=%s", item.public_id, user.public_id); return item

def archive_all_read(session, user):
    count = notification_repository.archive_all_read(session, user.id, datetime.now(UTC)); session.commit(); return count
