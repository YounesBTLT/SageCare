"""Conversation publique et notes internes des tickets."""

from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_current_user, get_db
from apps.backend.app.schemas.ticket_message import TicketMessageCreate, TicketMessageListResponse, TicketMessageRead
from apps.backend.app.services import ticket_message_service
from database.models import TicketMessageType, User

router = APIRouter(prefix="/tickets/{ticket_public_id}/messages", tags=["Ticket messages"])
Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=TicketMessageRead, status_code=status.HTTP_201_CREATED)
def create_message(ticket_public_id: UUID, payload: TicketMessageCreate, db: Db, user: CurrentUser):
    return ticket_message_service.create_message(db, ticket_public_id, user, payload.content, payload.message_type)


@router.get("", response_model=TicketMessageListResponse)
def list_messages(ticket_public_id: UUID, db: Db, user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    message_type: TicketMessageType | None = None, sort_order: Literal["asc", "desc"] = "asc"):
    return ticket_message_service.list_messages(db, ticket_public_id, user, page=page,
        page_size=page_size, message_type=message_type, sort_order=sort_order)


@router.get("/{message_public_id}", response_model=TicketMessageRead)
def get_message(ticket_public_id: UUID, message_public_id: UUID, db: Db, user: CurrentUser):
    return ticket_message_service.get_message(db, ticket_public_id, message_public_id, user)
