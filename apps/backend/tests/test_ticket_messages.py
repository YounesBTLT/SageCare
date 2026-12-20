"""Tests unitaires de validation des messages."""

from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from apps.backend.app.schemas.ticket_message import TicketMessageCreate
from apps.backend.app.services import ticket_message_service
from apps.backend.app.services.ticket_message_service import TicketMessageServiceError
from database.models import TicketMessageType, TicketStatus, UserRole


def test_blank_message_is_rejected() -> None:
    with pytest.raises(ValidationError): TicketMessageCreate(content="   ")


def test_too_long_message_is_rejected() -> None:
    with pytest.raises(ValidationError): TicketMessageCreate(content="x" * 10001)


def test_message_types_are_exact() -> None:
    assert {item.value for item in TicketMessageType} == {"public", "internal_note", "system"}


def test_closed_ticket_rejects_message(monkeypatch) -> None:
    ticket = SimpleNamespace(status=TicketStatus.CLOSED)
    actor = SimpleNamespace(role=UserRole.CLIENT)
    monkeypatch.setattr(ticket_message_service, "_ticket", lambda *_: ticket)
    with pytest.raises(TicketMessageServiceError) as error:
        ticket_message_service.create_message(SimpleNamespace(), "ticket", actor, "Bonjour", TicketMessageType.PUBLIC)
    assert error.value.code == "TICKET_CLOSED"
