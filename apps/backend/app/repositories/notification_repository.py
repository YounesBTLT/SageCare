from uuid import UUID
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload
from database.models import Notification, NotificationType

def create_notification(session: Session, **values) -> Notification:
    item = Notification(**values); session.add(item); session.flush(); return item

def create_notifications_bulk(session: Session, values: list[dict]) -> list[Notification]:
    items = [Notification(**value) for value in values]; session.add_all(items); session.flush(); return items

def get_by_public_id(session: Session, public_id: UUID, recipient_id: int) -> Notification | None:
    return session.execute(select(Notification).options(joinedload(Notification.actor), joinedload(Notification.ticket)).where(Notification.public_id == public_id, Notification.recipient_id == recipient_id)).scalar_one_or_none()

def _filters(recipient_id, is_read=None, notification_type=None, ticket_id=None, include_archived=False):
    filters = [Notification.recipient_id == recipient_id]
    if not include_archived: filters.append(Notification.is_archived.is_(False))
    if is_read is not None: filters.append(Notification.is_read == is_read)
    if notification_type is not None: filters.append(Notification.notification_type == notification_type)
    if ticket_id is not None: filters.append(Notification.ticket_id == ticket_id)
    return filters

def list_user_notifications(session, recipient_id, *, offset, limit, sort_order="desc", **kwargs):
    order = Notification.created_at.asc() if sort_order == "asc" else Notification.created_at.desc()
    return list(session.execute(select(Notification).options(joinedload(Notification.actor), joinedload(Notification.ticket)).where(*_filters(recipient_id, **kwargs)).order_by(order, Notification.id.desc()).offset(offset).limit(limit)).scalars().all())

def count_user_notifications(session, recipient_id, **kwargs):
    return int(session.execute(select(func.count()).select_from(Notification).where(*_filters(recipient_id, **kwargs))).scalar_one())

def count_unread_notifications(session, recipient_id):
    return count_user_notifications(session, recipient_id, is_read=False, include_archived=False)

def mark_all_as_read(session, recipient_id, now):
    result = session.execute(update(Notification).where(Notification.recipient_id == recipient_id, Notification.is_read.is_(False), Notification.is_archived.is_(False)).values(is_read=True, read_at=now)); return result.rowcount

def archive_all_read(session, recipient_id, now):
    result = session.execute(update(Notification).where(Notification.recipient_id == recipient_id, Notification.is_read.is_(True), Notification.is_archived.is_(False)).values(is_archived=True, archived_at=now)); return result.rowcount
