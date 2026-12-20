"""Requêtes SQLAlchemy 2.x des tickets."""

from uuid import UUID
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload
from database.models import Ticket


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _filters(statement: Select, *, status=None, priority=None, product=None, assigned=None,
             client_id=None, technician_id=None, search=None) -> Select:
    if status is not None: statement = statement.where(Ticket.status == status)
    if priority is not None: statement = statement.where(Ticket.priority == priority)
    if product: statement = statement.where(Ticket.product == product.strip())
    if assigned is True: statement = statement.where(Ticket.assigned_technician_id.is_not(None))
    if assigned is False: statement = statement.where(Ticket.assigned_technician_id.is_(None))
    if client_id is not None: statement = statement.where(Ticket.client_id == client_id)
    if technician_id is not None: statement = statement.where(Ticket.assigned_technician_id == technician_id)
    if search and search.strip():
        pattern = f"%{_escape_like(search.strip())}%"
        statement = statement.where(or_(Ticket.reference.ilike(pattern, escape="\\"), Ticket.title.ilike(pattern, escape="\\"), Ticket.description.ilike(pattern, escape="\\"), Ticket.product.ilike(pattern, escape="\\")))
    return statement


def create(session: Session, **values) -> Ticket:
    ticket = Ticket(**values)
    session.add(ticket)
    session.flush()
    return ticket


def get_by_public_id(session: Session, public_id: UUID, *, for_update=False) -> Ticket | None:
    statement = select(Ticket).options(selectinload(Ticket.client), selectinload(Ticket.assigned_technician)).where(Ticket.public_id == public_id)
    if for_update: statement = statement.with_for_update()
    return session.execute(statement).scalar_one_or_none()


def get_by_reference(session: Session, reference: str) -> Ticket | None:
    return session.execute(select(Ticket).where(Ticket.reference == reference)).scalar_one_or_none()


def count(session: Session, *, scope=None, **filters) -> int:
    statement = _filters(select(func.count()).select_from(Ticket), **filters)
    if scope is not None: statement = statement.where(scope)
    return int(session.execute(statement).scalar_one())


def list_tickets(session: Session, *, offset: int, limit: int, sort_by="created_at", sort_order="desc", scope=None, **filters) -> list[Ticket]:
    statement = _filters(select(Ticket), **filters)
    if scope is not None: statement = statement.where(scope)
    columns = {"created_at": Ticket.created_at, "updated_at": Ticket.updated_at, "priority": Ticket.priority, "status": Ticket.status}
    column = columns[sort_by]
    ordering = column.desc() if sort_order == "desc" else column.asc()
    statement = statement.options(selectinload(Ticket.client), selectinload(Ticket.assigned_technician)).order_by(ordering, Ticket.id.desc()).offset(offset).limit(limit)
    return list(session.execute(statement).scalars().all())


def update(session: Session, ticket: Ticket, **changes) -> Ticket:
    for field, value in changes.items(): setattr(ticket, field, value)
    session.flush()
    return ticket
