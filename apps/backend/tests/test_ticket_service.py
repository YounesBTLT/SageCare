"""Tests unitaires des règles de tickets."""

from types import SimpleNamespace
import pytest

from apps.backend.app.services.ticket_service import (
    TicketServiceError,
    can_transition_ticket_status,
    change_status,
    generate_reference,
)
from database.models import TicketStatus, UserRole


class SequenceResult:
    def scalar_one(self): return 42


class SequenceSession:
    def execute(self, _statement): return SequenceResult()


def test_reference_uses_year_and_database_sequence() -> None:
    assert generate_reference(SequenceSession()).startswith("TCK-")
    assert generate_reference(SequenceSession()).endswith("-000042")


@pytest.mark.parametrize("role,current,target", [
    (UserRole.CLIENT, TicketStatus.OPEN, TicketStatus.CANCELLED),
    (UserRole.CLIENT, TicketStatus.RESOLVED, TicketStatus.CLOSED),
    (UserRole.TECHNICIAN, TicketStatus.OPEN, TicketStatus.IN_PROGRESS),
    (UserRole.TECHNICIAN, TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED),
    (UserRole.ADMIN, TicketStatus.WAITING_CLIENT, TicketStatus.CANCELLED),
])
def test_allowed_transitions(role, current, target) -> None:
    assert can_transition_ticket_status(current, target, role)


@pytest.mark.parametrize("role,current,target", [
    (UserRole.CLIENT, TicketStatus.OPEN, TicketStatus.CLOSED),
    (UserRole.CLIENT, TicketStatus.OPEN, TicketStatus.IN_PROGRESS),
    (UserRole.TECHNICIAN, TicketStatus.OPEN, TicketStatus.RESOLVED),
])
def test_forbidden_transitions(role, current, target) -> None:
    assert not can_transition_ticket_status(current, target, role)


def test_resolution_requires_summary(monkeypatch) -> None:
    ticket = SimpleNamespace(
        public_id="ticket", status=TicketStatus.IN_PROGRESS,
        assigned_technician_id=2, client_id=1, resolution_summary=None,
    )
    actor = SimpleNamespace(id=2, public_id="tech", role=UserRole.TECHNICIAN)
    monkeypatch.setattr("apps.backend.app.services.ticket_service._get", lambda *_args, **_kwargs: ticket)
    with pytest.raises(TicketServiceError) as error:
        change_status(SimpleNamespace(), "ticket", actor, TicketStatus.RESOLVED)
    assert error.value.code == "RESOLUTION_REQUIRED"


def test_ticket_routes_require_access_token(client) -> None:
    assert client.get("/api/v1/tickets").status_code == 401
    assert client.post("/api/v1/tickets", json={
        "title": "Erreur Sage", "description": "Une description assez longue"
    }).status_code == 401
