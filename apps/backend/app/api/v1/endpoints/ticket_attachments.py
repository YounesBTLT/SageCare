"""Upload et téléchargement contrôlé des pièces jointes."""

from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_current_user, get_db
from apps.backend.app.schemas.ticket_attachment import TicketAttachmentListResponse, TicketAttachmentRead
from apps.backend.app.services import ticket_attachment_service
from database.models import AttachmentVisibility, User

router = APIRouter(prefix="/tickets/{ticket_public_id}/attachments", tags=["Ticket attachments"])
Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=TicketAttachmentRead, status_code=status.HTTP_201_CREATED)
async def upload_attachment(ticket_public_id: UUID, db: Db, user: CurrentUser,
    file: Annotated[UploadFile, File()], visibility: Annotated[AttachmentVisibility, Form()] = AttachmentVisibility.PUBLIC,
    message_public_id: Annotated[UUID | None, Form()] = None):
    return await ticket_attachment_service.upload_attachment(db, ticket_public_id, user, file, visibility, message_public_id)


@router.get("", response_model=TicketAttachmentListResponse)
def list_attachments(ticket_public_id: UUID, db: Db, user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    visibility: AttachmentVisibility | None = None, message_public_id: UUID | None = None,
    sort_order: Literal["asc", "desc"] = "desc"):
    return ticket_attachment_service.list_attachments(db, ticket_public_id, user, page=page,
        page_size=page_size, visibility=visibility, message_public_id=message_public_id, sort_order=sort_order)


@router.get("/{attachment_public_id}/download")
def download_attachment(ticket_public_id: UUID, attachment_public_id: UUID, db: Db, user: CurrentUser):
    attachment, path = ticket_attachment_service.get_download(db, ticket_public_id, attachment_public_id, user)
    return FileResponse(path, media_type=attachment.mime_type, filename=attachment.original_filename,
        content_disposition_type="attachment", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})


@router.post("/{attachment_public_id}/deactivate", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_attachment(ticket_public_id: UUID, attachment_public_id: UUID, db: Db, user: CurrentUser):
    ticket_attachment_service.deactivate(db, ticket_public_id, attachment_public_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
