"""Consultation en lecture seule de l'historique des tickets."""

from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_current_user, get_db
from apps.backend.app.schemas.ticket_history import TicketHistoryListResponse
from apps.backend.app.services import ticket_history_service
from database.models import TicketHistoryEventType, User

router = APIRouter(prefix="/tickets/{ticket_public_id}/history", tags=["Ticket history"])
Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("", response_model=TicketHistoryListResponse)
def list_history(ticket_public_id: UUID, db: Db, user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    event_type: TicketHistoryEventType | None = None, public_only: bool | None = None,
    sort_order: Literal["asc", "desc"] = "asc"):
    return ticket_history_service.list_history(db, ticket_public_id, user, page=page,
        page_size=page_size, event_type=event_type, public_only=public_only, sort_order=sort_order)
