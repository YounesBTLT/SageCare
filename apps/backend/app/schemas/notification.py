from datetime import datetime
from math import ceil
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict
from database.models.enums import NotificationType, UserRole

class NotificationActor(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    first_name: str
    last_name: str
    role: UserRole

class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    notification_type: NotificationType
    title: str
    message: str
    entity_type: str | None
    entity_public_id: UUID | None
    ticket_public_id: UUID | None
    actor: NotificationActor | None
    is_read: bool
    read_at: datetime | None
    is_archived: bool
    created_at: datetime

class NotificationListResponse(BaseModel):
    items: list[NotificationRead]
    page: int
    page_size: int
    total: int
    total_pages: int
    unread_count: int

class NotificationCountResponse(BaseModel):
    unread_count: int
    total_count: int | None = None

class NotificationMarkReadResponse(BaseModel):
    public_id: UUID
    is_read: bool
    read_at: datetime | None

class NotificationBulkResponse(BaseModel):
    updated_count: int
