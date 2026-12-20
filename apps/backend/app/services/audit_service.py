"""Service centralisé du journal d'audit global."""

import logging
from math import ceil
from uuid import UUID

from apps.backend.app.repositories import audit_log_repository
from apps.backend.app.schemas.audit_log import AuditLogListResponse
from apps.backend.app.services.ticket_service import TicketServiceError
from database.models import AuditLog

SENSITIVE_PARTS = ("password", "token", "secret", "api_key", "authorization", "encrypted", "credential")
LOGGER = logging.getLogger("sagecare.audit")


class AuditLogNotFound(TicketServiceError):
    def __init__(self): super().__init__("AUDIT_LOG_NOT_FOUND", "Événement d'audit introuvable.", 404)


def _safe_metadata(value):
    if not isinstance(value, dict): return None
    result = {}
    for key, item in value.items():
        if any(part in str(key).lower() for part in SENSITIVE_PARTS): continue
        if isinstance(item, dict): result[str(key)] = _safe_metadata(item)
        elif isinstance(item, (str, int, float, bool)) or item is None: result[str(key)] = str(item)[:1000] if isinstance(item, str) else item
        elif isinstance(item, (list, tuple)): result[str(key)] = [str(entry)[:200] for entry in item[:50]]
    return result or None


def log_event(session, *, action, resource_type, description, actor=None, actor_email=None, actor_role=None, resource_id=None, status="SUCCESS", severity="INFO", metadata=None, ip_address=None):
    entry = AuditLog(
        actor_user_id=getattr(actor, "id", None),
        actor_email=(getattr(actor, "email", None) or actor_email or "")[:320] or None,
        actor_role=(getattr(getattr(actor, "role", None), "value", None) or actor_role or "")[:30] or None,
        action=str(action).upper()[:100], resource_type=str(resource_type).lower()[:50],
        resource_id=str(resource_id)[:100] if resource_id is not None else None,
        description=str(description)[:2000], status=str(status).upper()[:20], severity=str(severity).upper()[:20],
        event_metadata=_safe_metadata(metadata), ip_address=(ip_address or "")[:45] or None,
    )
    if not hasattr(session, "add") or not hasattr(session, "flush"):
        return None
    try:
        if hasattr(session, "begin_nested"):
            with session.begin_nested():
                session.add(entry); session.flush()
        else:
            session.add(entry); session.flush()
        return entry
    except Exception as error:
        LOGGER.warning("Écriture du journal d'audit impossible action=%s type=%s", action, type(error).__name__)
        return None


def list_logs(session, *, page=1, page_size=25, **filters):
    sort_order = filters.pop("sort_order", "desc")
    total = audit_log_repository.count(session, **filters)
    items = audit_log_repository.list_logs(session, offset=(page-1)*page_size, limit=page_size, sort_order=sort_order, **filters)
    return AuditLogListResponse(items=items, page=page, page_size=page_size, total=total, total_pages=ceil(total/page_size) if total else 0)


def get_log(session, public_id: UUID):
    item = audit_log_repository.get_by_public_id(session, public_id)
    if item is None: raise AuditLogNotFound()
    return item
