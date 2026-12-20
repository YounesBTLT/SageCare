"""Contrats publics des tickets."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator
from database.models.enums import TicketPriority, TicketStatus, UserRole


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    first_name: str
    last_name: str
    role: UserRole


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=10, max_length=10000)
    category: str | None = Field(default=None, max_length=100)
    product: str | None = Field(default=None, max_length=255)


class TicketUpdateByClient(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=10, max_length=10000)
    category: str | None = Field(default=None, max_length=100)
    product: str | None = Field(default=None, max_length=255)


class TicketUpdateByTechnician(BaseModel):
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    resolution_summary: str | None = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def not_empty(self):
        if not self.model_fields_set:
            raise ValueError("Au moins un champ doit être fourni")
        return self


class TicketPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=10, max_length=10000)
    category: str | None = Field(default=None, max_length=100)
    product: str | None = Field(default=None, max_length=255)
    priority: TicketPriority | None = None
    resolution_summary: str | None = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def has_changes(self):
        if not self.model_fields_set:
            raise ValueError("Au moins un champ doit être fourni")
        return self


class TicketAssign(BaseModel):
    technician_public_id: UUID


class TicketStatusUpdate(BaseModel):
    status: TicketStatus
    resolution_summary: str | None = Field(default=None, max_length=10000)


class TicketPriorityUpdate(BaseModel):
    priority: TicketPriority


class TicketResolve(BaseModel):
    resolution_summary: str = Field(min_length=3, max_length=10000)


class TicketListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    reference: str
    title: str
    status: TicketStatus
    priority: TicketPriority
    category: str | None
    product: str | None
    client: UserSummary
    assigned_technician: UserSummary | None
    created_at: datetime
    updated_at: datetime


class TicketRead(TicketListItem):
    description: str
    resolution_summary: str | None
    resolved_at: datetime | None
    closed_at: datetime | None


class TicketListResponse(BaseModel):
    items: list[TicketListItem]
    page: int
    page_size: int
    total: int
    total_pages: int
