"""Énumérations persistées et partagées par SageCare."""

from enum import Enum


class UserRole(str, Enum):
    """Rôles applicatifs fixes de la première version."""

    CLIENT = "client"
    TECHNICIAN = "technician"
    ADMIN = "admin"


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING_CLIENT = "waiting_client"
    RESOLVED = "resolved"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketMessageType(str, Enum):
    PUBLIC = "public"
    INTERNAL_NOTE = "internal_note"
    SYSTEM = "system"


class TicketHistoryEventType(str, Enum):
    CREATED = "created"
    UPDATED = "updated"
    ASSIGNED = "assigned"
    REASSIGNED = "reassigned"
    STATUS_CHANGED = "status_changed"
    PRIORITY_CHANGED = "priority_changed"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REOPENED = "reopened"
    CANCELLED = "cancelled"
    MESSAGE_ADDED = "message_added"
    INTERNAL_NOTE_ADDED = "internal_note_added"
    ATTACHMENT_ADDED = "attachment_added"
    ATTACHMENT_DEACTIVATED = "attachment_deactivated"


class AttachmentVisibility(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"


class NotificationType(str, Enum):
    TICKET_CREATED = "ticket_created"
    TICKET_ASSIGNED = "ticket_assigned"
    TICKET_REASSIGNED = "ticket_reassigned"
    TICKET_STATUS_CHANGED = "ticket_status_changed"
    TICKET_MESSAGE_RECEIVED = "ticket_message_received"
    TICKET_INTERNAL_EVENT = "ticket_internal_event"
    TICKET_RESOLVED = "ticket_resolved"
    TICKET_CLOSED = "ticket_closed"
    TICKET_REOPENED = "ticket_reopened"
    ATTACHMENT_ADDED = "attachment_added"
    CRITICAL_TICKET = "critical_ticket"
