"""Contrats publics du journal d'audit."""

from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class AuditActor(BaseModel):
    public_id: UUID
    first_name: str
    last_name: str
    email: str
    model_config = ConfigDict(from_attributes=True)


class AuditLogRead(BaseModel):
    public_id: UUID
    created_at: datetime
    actor_email: str | None
    actor_role: str | None
    action: str
    resource_type: str
    resource_id: str | None
    description: str
    status: str
    severity: str
    metadata: dict[str, Any] | None = Field(default=None, validation_alias="event_metadata")
    ip_address: str | None
    actor: AuditActor | None
    model_config = ConfigDict(from_attributes=True)


class AuditLogListResponse(BaseModel):
    items: list[AuditLogRead]
    page: int
    page_size: int
    total: int
    total_pages: int
