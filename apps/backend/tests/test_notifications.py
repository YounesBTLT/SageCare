from uuid import uuid4
from database.models import Notification, NotificationType, User, UserRole
from apps.backend.app.schemas.notification import NotificationRead
from apps.backend.app.services import notification_service

class FakeSession:
    def __init__(self): self.items=[]
    def add(self, item): self.items.append(item)
    def flush(self):
        for i, item in enumerate(self.items, 1): item.id=i

def user(identifier, role=UserRole.CLIENT):
    return User(id=identifier, public_id=uuid4(), email=f"u{identifier}@test.local", password_hash="x", first_name="A", last_name="B", role=role)

def test_notification_type_values_are_stable():
    assert NotificationType.TICKET_CREATED.value == "ticket_created"
    assert NotificationType.ATTACHMENT_ADDED.value == "attachment_added"

def test_creation_deduplicates_recipients_and_avoids_self_notification():
    session=FakeSession(); actor=user(1); recipient=user(2)
    items=notification_service.create_notifications_for_users(session, [recipient, recipient, actor], notification_type=NotificationType.TICKET_ASSIGNED, title="A", message="B", actor=actor)
    assert len(items) == 1
    assert items[0].recipient is recipient

def test_schema_never_exposes_internal_ids_or_metadata():
    recipient=user(2); item=Notification(id=9, public_id=uuid4(), recipient=recipient, notification_type=NotificationType.TICKET_CREATED, title="Titre", message="Message", is_read=False, is_archived=False, actor=None)
    from datetime import UTC, datetime
    item.created_at=datetime.now(UTC)
    payload=NotificationRead.model_validate(item).model_dump()
    assert not {"id", "recipient_id", "actor_id", "ticket_id", "metadata", "event_metadata"} & payload.keys()

def test_notifications_require_authentication(client):
    assert client.get("/api/v1/notifications").status_code == 401
    assert client.get("/api/v1/notifications/unread-count").status_code == 401
