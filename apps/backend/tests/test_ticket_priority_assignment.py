"""Permissions de priorité et d'affectation des tickets."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from apps.backend.app.schemas.ticket import TicketCreate
from apps.backend.app.services import notification_service, ticket_service
from database.models import TicketHistoryEventType, TicketPriority, UserRole


def user(role, *, active=True, user_id=1):
    return SimpleNamespace(id=user_id, public_id=uuid4(), role=role, is_active=active,
                           first_name="Test", last_name="User", email="test@example.com")


def ticket(technician=None):
    client = user(UserRole.CLIENT, user_id=10)
    return SimpleNamespace(public_id=uuid4(), reference="TCK-2026-000001",
        title="Incident Sage", description="Description suffisamment longue",
        priority=TicketPriority.MEDIUM, client=client, client_id=client.id,
        assigned_technician=technician,
        assigned_technician_id=technician.id if technician else None)


def test_client_create_schema_rejects_priority() -> None:
    with pytest.raises(ValidationError):
        TicketCreate(title="Incident Sage", description="Description suffisamment longue", priority="critical")


def test_service_always_applies_medium_on_client_creation(monkeypatch) -> None:
    actor = user(UserRole.CLIENT)
    created = ticket()
    captured = {}
    session = SimpleNamespace(commit=lambda: None)
    monkeypatch.setattr(ticket_service, "generate_reference", lambda *_: created.reference)
    monkeypatch.setattr(ticket_service.ticket_repository, "create", lambda _session, **values: (captured.update(values), setattr(created, "priority", values["priority"]), created)[-1])
    monkeypatch.setattr(ticket_service.ticket_history_repository, "record_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(ticket_service.user_repository, "list_active_by_role", lambda *_: [])
    monkeypatch.setattr(notification_service, "create_notification", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(notification_service, "create_notifications_for_users", lambda *_args, **_kwargs: None)

    result = ticket_service.create_ticket(session, actor, {
        "title": "Incident Sage", "description": "Description suffisamment longue",
        "priority": TicketPriority.CRITICAL,
    })

    assert result.priority == TicketPriority.MEDIUM
    assert captured["priority"] == TicketPriority.MEDIUM


def test_client_cannot_change_priority(monkeypatch) -> None:
    monkeypatch.setattr(ticket_service, "_get", lambda *_args, **_kwargs: ticket())
    with pytest.raises(ticket_service.TicketServiceError) as error:
        ticket_service.change_priority(SimpleNamespace(), uuid4(), user(UserRole.CLIENT), TicketPriority.HIGH)
    assert error.value.status_code == 403


@pytest.mark.parametrize("role", [UserRole.TECHNICIAN, UserRole.ADMIN])
def test_authorized_roles_change_priority_and_record_history(monkeypatch, role) -> None:
    actor = user(role, user_id=2)
    current = ticket(actor if role == UserRole.TECHNICIAN else None)
    events = []
    session = SimpleNamespace(commit=lambda: None)
    monkeypatch.setattr(ticket_service, "_get", lambda *_args, **_kwargs: current)
    monkeypatch.setattr(ticket_service.ticket_repository, "update", lambda _session, item, **changes: [setattr(item, key, value) for key, value in changes.items()])
    monkeypatch.setattr(ticket_service.ticket_history_repository, "record_event", lambda *args, **kwargs: events.append((args, kwargs)))

    result = ticket_service.change_priority(session, current.public_id, actor, TicketPriority.HIGH)

    assert result.priority == TicketPriority.HIGH
    assert events[0][0][3] == TicketHistoryEventType.PRIORITY_CHANGED
    assert events[0][1]["old_value"] == "medium"
    assert events[0][1]["new_value"] == "high"


def test_admin_assignment_and_reassignment_are_historized(monkeypatch) -> None:
    admin = user(UserRole.ADMIN, user_id=50)
    first = user(UserRole.TECHNICIAN, user_id=2)
    second = user(UserRole.TECHNICIAN, user_id=3)
    current = ticket()
    events = []
    session = SimpleNamespace(commit=lambda: None)
    monkeypatch.setattr(ticket_service, "_get", lambda *_args, **_kwargs: current)
    monkeypatch.setattr(ticket_service.user_repository, "get_by_public_id", lambda _session, public_id: first if public_id == first.public_id else second)
    def update(_session, item, **changes):
        item.assigned_technician = changes["assigned_technician"]
        item.assigned_technician_id = item.assigned_technician.id
    monkeypatch.setattr(ticket_service.ticket_repository, "update", update)
    monkeypatch.setattr(ticket_service.ticket_history_repository, "record_event", lambda *args, **kwargs: events.append(args[3]))
    monkeypatch.setattr(notification_service, "create_notification", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(notification_service, "create_notifications_for_users", lambda *_args, **_kwargs: None)

    ticket_service.assign_ticket(session, current.public_id, admin, first.public_id)
    ticket_service.assign_ticket(session, current.public_id, admin, second.public_id)

    assert events == [TicketHistoryEventType.ASSIGNED, TicketHistoryEventType.REASSIGNED]
    assert current.assigned_technician is second


@pytest.mark.parametrize("technician", [None, user(UserRole.CLIENT), user(UserRole.TECHNICIAN, active=False)])
def test_admin_cannot_assign_an_invalid_technician(monkeypatch, technician) -> None:
    monkeypatch.setattr(ticket_service, "_get", lambda *_args, **_kwargs: ticket())
    monkeypatch.setattr(ticket_service.user_repository, "get_by_public_id", lambda *_: technician)
    with pytest.raises(ticket_service.TicketServiceError) as error:
        ticket_service.assign_ticket(SimpleNamespace(), uuid4(), user(UserRole.ADMIN), uuid4())
    assert error.value.status_code in {400, 404}


@pytest.mark.parametrize("role", [UserRole.CLIENT, UserRole.TECHNICIAN])
def test_only_admin_can_assign(role) -> None:
    with pytest.raises(ticket_service.TicketServiceError) as error:
        ticket_service.assign_ticket(SimpleNamespace(), uuid4(), user(role), uuid4())
    assert error.value.status_code == 403
