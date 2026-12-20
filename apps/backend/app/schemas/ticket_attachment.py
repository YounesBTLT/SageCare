"""Contrats publics des pièces jointes."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict
from database.models import AttachmentVisibility, UserRole


class TicketAttachmentAuthor(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    first_name: str
    last_name: str
    role: UserRole


class TicketAttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    original_filename: str
    mime_type: str
    extension: str | None
    size_bytes: int
    visibility: AttachmentVisibility
    uploaded_by: TicketAttachmentAuthor
    message_public_id: UUID | None
    created_at: datetime


class TicketAttachmentListResponse(BaseModel):
    items: list[TicketAttachmentRead]
    page: int
    page_size: int
    total: int
    total_pages: int


TicketAttachmentUploadResponse = TicketAttachmentRead
