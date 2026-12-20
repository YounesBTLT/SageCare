"""Schémas publics des messages de tickets."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator
from database.models.enums import TicketMessageType, UserRole


class TicketMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    message_type: TicketMessageType = TicketMessageType.PUBLIC

    @field_validator("content")
    @classmethod
    def content_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value: raise ValueError("Le message ne peut pas être vide")
        return value


class TicketMessageUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class TicketMessageAuthor(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    first_name: str
    last_name: str
    role: UserRole


class TicketMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    message_type: TicketMessageType
    content: str
    author: TicketMessageAuthor
    is_edited: bool
    edited_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TicketMessageListResponse(BaseModel):
    items: list[TicketMessageRead]
    page: int
    page_size: int
    total: int
    total_pages: int
