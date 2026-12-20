"""API v1 de gestion des tickets."""

from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_current_user, get_db
from apps.backend.app.schemas.ticket import TicketAssign, TicketCreate, TicketListResponse, TicketPatch, TicketPriorityUpdate, TicketRead, TicketResolve, TicketStatusUpdate
from apps.backend.app.services import ticket_service
from database.models import TicketPriority, TicketStatus, User

router = APIRouter(prefix="/tickets", tags=["Tickets"])
Db = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, db: Db, user: CurrentUser):
    return ticket_service.create_ticket(db, user, payload.model_dump())


@router.get("", response_model=TicketListResponse)
def list_tickets(
    db: Db, user: CurrentUser, page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    ticket_status: Annotated[TicketStatus | None, Query(alias="status")] = None,
    priority: TicketPriority | None = None, product: str | None = None,
    assigned: bool | None = None, client_public_id: UUID | None = None,
    technician_public_id: UUID | None = None, search: str | None = None,
    sort_by: Literal["created_at", "updated_at", "priority", "status"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
):
    return ticket_service.list_tickets(db, user, page=page, page_size=page_size,
        status=ticket_status, priority=priority, product=product, assigned=assigned,
        client_public_id=client_public_id, technician_public_id=technician_public_id,
        search=search, sort_by=sort_by, sort_order=sort_order)


@router.get("/{ticket_public_id}", response_model=TicketRead)
def get_ticket(ticket_public_id: UUID, db: Db, user: CurrentUser):
    return ticket_service.get_ticket(db, ticket_public_id, user)


@router.patch("/{ticket_public_id}", response_model=TicketRead)
def update_ticket(ticket_public_id: UUID, payload: TicketPatch, db: Db, user: CurrentUser):
    return ticket_service.update_ticket(db, ticket_public_id, user, payload.model_dump(exclude_unset=True))


@router.post("/{ticket_public_id}/assign", response_model=TicketRead)
def assign_ticket(ticket_public_id: UUID, payload: TicketAssign, db: Db, user: CurrentUser):
    return ticket_service.assign_ticket(db, ticket_public_id, user, payload.technician_public_id)


@router.post("/{ticket_public_id}/take", response_model=TicketRead)
def take_ticket(ticket_public_id: UUID, db: Db, user: CurrentUser):
    return ticket_service.take_ticket(db, ticket_public_id, user)


@router.patch("/{ticket_public_id}/status", response_model=TicketRead)
def change_status(ticket_public_id: UUID, payload: TicketStatusUpdate, db: Db, user: CurrentUser):
    return ticket_service.change_status(db, ticket_public_id, user, payload.status, payload.resolution_summary)


@router.patch("/{ticket_public_id}/priority", response_model=TicketRead)
def change_priority(ticket_public_id: UUID, payload: TicketPriorityUpdate, db: Db, user: CurrentUser):
    return ticket_service.change_priority(db, ticket_public_id, user, payload.priority)


@router.post("/{ticket_public_id}/resolve", response_model=TicketRead)
def resolve_ticket(ticket_public_id: UUID, payload: TicketResolve, db: Db, user: CurrentUser):
    return ticket_service.change_status(db, ticket_public_id, user, TicketStatus.RESOLVED, payload.resolution_summary)


@router.post("/{ticket_public_id}/close", response_model=TicketRead)
def close_ticket(ticket_public_id: UUID, db: Db, user: CurrentUser):
    return ticket_service.change_status(db, ticket_public_id, user, TicketStatus.CLOSED)
