from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_current_user, get_db
from apps.backend.app.schemas.notification import NotificationBulkResponse, NotificationCountResponse, NotificationListResponse, NotificationMarkReadResponse, NotificationRead
from apps.backend.app.services import notification_service
from database.models import NotificationType, User

router = APIRouter(prefix="/notifications", tags=["Notifications"])
Db = Annotated[Session, Depends(get_db)]; CurrentUser = Annotated[User, Depends(get_current_user)]

@router.get("", response_model=NotificationListResponse)
def list_notifications(db: Db, user: CurrentUser, page: Annotated[int, Query(ge=1)]=1, page_size: Annotated[int, Query(ge=1, le=100)]=20, is_read: bool|None=None, notification_type: NotificationType|None=None, ticket_public_id: UUID|None=None, include_archived: bool=False, sort_order: Literal["asc","desc"]="desc"):
    return notification_service.list_notifications(db, user, page=page, page_size=page_size, is_read=is_read, notification_type=notification_type, ticket_public_id=ticket_public_id, include_archived=include_archived, sort_order=sort_order)

@router.get("/unread-count", response_model=NotificationCountResponse)
def unread_count(db: Db, user: CurrentUser): return notification_service.get_counts(db, user)

@router.post("/read-all", response_model=NotificationBulkResponse)
def read_all(db: Db, user: CurrentUser): return {"updated_count": notification_service.mark_all_as_read(db, user)}

@router.post("/archive-all-read", response_model=NotificationBulkResponse)
def archive_all_read(db: Db, user: CurrentUser): return {"updated_count": notification_service.archive_all_read(db, user)}

@router.get("/{notification_public_id}", response_model=NotificationRead)
def get_notification(notification_public_id: UUID, db: Db, user: CurrentUser): return notification_service.get_notification(db, notification_public_id, user)

@router.patch("/{notification_public_id}/read", response_model=NotificationMarkReadResponse)
def mark_read(notification_public_id: UUID, db: Db, user: CurrentUser): return notification_service.mark_as_read(db, notification_public_id, user)

@router.post("/{notification_public_id}/archive", response_model=NotificationRead)
def archive(notification_public_id: UUID, db: Db, user: CurrentUser): return notification_service.archive_notification(db, notification_public_id, user)
