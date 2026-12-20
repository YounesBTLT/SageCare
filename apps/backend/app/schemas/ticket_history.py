"""Schémas de la piste d'audit des tickets."""

from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from database.models.enums import TicketHistoryEventType, UserRole


class TicketHistoryActor(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    first_name: str
    last_name: str
    role: UserRole


class TicketHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    event_type: TicketHistoryEventType
    field_name: str | None
    old_value: str | None
    new_value: str | None
    metadata: dict[str, Any] | None = Field(default=None, validation_alias="event_metadata")
    is_public: bool
    actor: TicketHistoryActor | None
    created_at: datetime


class TicketPublicHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    event_type: TicketHistoryEventType
    field_name: str | None
    new_value: str | None
    actor: TicketHistoryActor | None
    created_at: datetime


class TicketHistoryListResponse(BaseModel):
    items: list[TicketHistoryRead | TicketPublicHistoryRead]
    page: int
    page_size: int
    total: int
    total_pages: int
