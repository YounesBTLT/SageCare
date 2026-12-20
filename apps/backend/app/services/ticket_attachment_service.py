"""Validation, stockage et autorisations des pièces jointes."""

import logging
from math import ceil
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from apps.backend.app.core.config import settings
from apps.backend.app.repositories import ticket_attachment_repository, ticket_history_repository, ticket_message_repository, user_repository
from apps.backend.app.schemas.ticket_attachment import TicketAttachmentListResponse
from apps.backend.app.services import file_storage_service, ticket_service
from apps.backend.app.services.file_storage_service import FileStorageError
from apps.backend.app.services.ticket_service import TicketServiceError
from database.models import AttachmentVisibility, NotificationType, TicketHistoryEventType, TicketMessageType, TicketStatus, UserRole

LOGGER = logging.getLogger("sagecare.attachments")


class TicketAttachmentServiceError(TicketServiceError): pass


def _ticket(session, public_id, actor, *, lock=False):
    ticket = ticket_service._get(session, public_id, lock=lock)
    ticket_service._require_read(ticket, actor)
    return ticket


def _message(session, ticket, message_public_id, actor, visibility):
    if message_public_id is None: return None
    message = ticket_message_repository.get_by_public_id(session, ticket.id, message_public_id)
    if message is None: raise TicketAttachmentServiceError("MESSAGE_NOT_IN_TICKET", "Message absent de ce ticket", 400)
    if actor.role == UserRole.CLIENT and message.message_type != TicketMessageType.PUBLIC:
        raise TicketAttachmentServiceError("MESSAGE_NOT_IN_TICKET", "Message absent de ce ticket", 400)
    expected = AttachmentVisibility.PUBLIC if message.message_type == TicketMessageType.PUBLIC else AttachmentVisibility.INTERNAL
    if visibility != expected:
        raise TicketAttachmentServiceError("INVALID_ATTACHMENT_VISIBILITY", "Visibilité incohérente avec le message", 400)
    return message


async def upload_attachment(session: Session, ticket_public_id: UUID, actor, upload_file, visibility, message_public_id=None):
    ticket = _ticket(session, ticket_public_id, actor, lock=True)
    if actor.role == UserRole.TECHNICIAN:
        raise TicketAttachmentServiceError("ATTACHMENT_UPLOAD_FORBIDDEN", "Ajout de pièces jointes interdit au technicien", 403)
    if ticket.status == TicketStatus.CLOSED: raise TicketAttachmentServiceError("TICKET_CLOSED", "Ticket fermé", 409)
    if actor.role == UserRole.CLIENT and visibility != AttachmentVisibility.PUBLIC:
        raise TicketAttachmentServiceError("INVALID_ATTACHMENT_VISIBILITY", "Le client peut uniquement ajouter un fichier public", 403)
    if ticket_attachment_repository.count_active_attachments(session, ticket.id) >= settings.max_attachments_per_ticket:
        raise TicketAttachmentServiceError("ATTACHMENT_LIMIT_REACHED", "Limite de pièces jointes atteinte", 409)
    message = _message(session, ticket, message_public_id, actor, visibility)
    attachment_id = uuid4(); stored = None
    try:
        stored = await file_storage_service.save_file(upload_file, ticket.public_id, attachment_id)
        attachment = ticket_attachment_repository.create_attachment(session, public_id=attachment_id,
            ticket=ticket, message=message, uploaded_by=actor, visibility=visibility,
            original_filename=stored.original_filename, stored_filename=stored.stored_filename,
            storage_path=stored.storage_path, mime_type=stored.mime_type, extension=stored.extension,
            size_bytes=stored.size_bytes, sha256=stored.sha256)
        ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.ATTACHMENT_ADDED,
            metadata={"attachment_public_id": str(attachment.public_id), "original_filename": attachment.original_filename,
                      "size_bytes": attachment.size_bytes, "visibility": visibility.value},
            is_public=visibility == AttachmentVisibility.PUBLIC)
        from apps.backend.app.services import notification_service
        if visibility == AttachmentVisibility.PUBLIC:
            recipients = ([ticket.assigned_technician] if actor.role == UserRole.CLIENT and ticket.assigned_technician else
                          user_repository.list_active_by_role(session, UserRole.ADMIN) if actor.role == UserRole.CLIENT else [ticket.client])
        else:
            recipients = [ticket.assigned_technician] + user_repository.list_active_by_role(session, UserRole.ADMIN)
        notification_service.create_notifications_for_users(session, recipients, notification_type=NotificationType.ATTACHMENT_ADDED, title="Nouvelle pièce jointe", message=f"Une pièce jointe a été ajoutée au ticket {ticket.reference}.", actor=actor, ticket=ticket, entity_type="attachment", entity_public_id=attachment.public_id)
        session.commit()
    except FileStorageError as error:
        session.rollback(); raise TicketAttachmentServiceError(error.code, error.message, 413 if error.code == "ATTACHMENT_TOO_LARGE" else 422) from error
    except Exception:
        session.rollback()
        if stored: file_storage_service.delete_file(stored.storage_path)
        raise
    LOGGER.info("Pièce jointe ajoutée ticket=%s attachment=%s user=%s visibility=%s", ticket.public_id, attachment.public_id, actor.public_id, visibility.value)
    return attachment


def list_attachments(session, ticket_public_id, actor, *, page=1, page_size=20, visibility=None, message_public_id=None, sort_order="desc"):
    ticket = _ticket(session, ticket_public_id, actor)
    public_only = actor.role == UserRole.CLIENT
    if public_only and visibility not in (None, AttachmentVisibility.PUBLIC):
        raise TicketAttachmentServiceError("ATTACHMENT_ACCESS_DENIED", "Visibilité interdite", 403)
    message_id = None
    if message_public_id:
        message = ticket_message_repository.get_by_public_id(session, ticket.id, message_public_id)
        if message is None or (public_only and message.message_type != TicketMessageType.PUBLIC):
            raise TicketAttachmentServiceError("MESSAGE_NOT_IN_TICKET", "Message absent de ce ticket", 400)
        message_id = message.id
    filters = dict(public_only=public_only, visibility=visibility, message_id=message_id)
    total = ticket_attachment_repository.count_ticket_attachments(session, ticket.id, **filters)
    items = ticket_attachment_repository.list_ticket_attachments(session, ticket.id, offset=(page-1)*page_size, limit=page_size, sort_order=sort_order, **filters)
    return TicketAttachmentListResponse(items=items, page=page, page_size=page_size, total=total, total_pages=ceil(total/page_size) if total else 0)


def get_download(session, ticket_public_id, attachment_public_id, actor):
    ticket = _ticket(session, ticket_public_id, actor)
    attachment = ticket_attachment_repository.get_by_public_id(session, ticket.id, attachment_public_id)
    if attachment is None: raise TicketAttachmentServiceError("ATTACHMENT_NOT_FOUND", "Pièce jointe introuvable", 404)
    if actor.role == UserRole.CLIENT and attachment.visibility != AttachmentVisibility.PUBLIC:
        raise TicketAttachmentServiceError("ATTACHMENT_NOT_FOUND", "Pièce jointe introuvable", 404)
    try: path = file_storage_service.open_file(attachment.storage_path)
    except FileStorageError as error:
        raise TicketAttachmentServiceError(
            error.code,
            "La pièce jointe est temporairement indisponible.",
            404,
        ) from error
    from apps.backend.app.services import audit_service
    audit_service.log_event(session, actor=actor, action="ATTACHMENT_DOWNLOADED", resource_type="attachment", resource_id=attachment.public_id, description=f"Pièce jointe {attachment.original_filename} consultée.", metadata={"ticket_id": str(ticket.public_id), "filename": attachment.original_filename})
    session.commit()
    return attachment, path


def deactivate(session, ticket_public_id, attachment_public_id, actor):
    if actor.role != UserRole.ADMIN: raise TicketAttachmentServiceError("ATTACHMENT_ACCESS_DENIED", "Désactivation réservée à l'administrateur", 403)
    ticket = _ticket(session, ticket_public_id, actor, lock=True)
    attachment = ticket_attachment_repository.get_by_public_id(session, ticket.id, attachment_public_id, active_only=False)
    if attachment is None: raise TicketAttachmentServiceError("ATTACHMENT_NOT_FOUND", "Pièce jointe introuvable", 404)
    if not attachment.is_active: raise TicketAttachmentServiceError("ATTACHMENT_ALREADY_INACTIVE", "Pièce jointe déjà désactivée", 409)
    ticket_attachment_repository.deactivate_attachment(session, attachment)
    ticket_history_repository.record_event(session, ticket, actor, TicketHistoryEventType.ATTACHMENT_DEACTIVATED,
        metadata={"attachment_public_id": str(attachment.public_id), "visibility": attachment.visibility.value},
        is_public=attachment.visibility == AttachmentVisibility.PUBLIC)
    session.commit(); return attachment
