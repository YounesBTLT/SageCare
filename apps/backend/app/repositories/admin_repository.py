"""Agrégations SQLAlchemy réservées au tableau de bord administrateur."""

from datetime import UTC, datetime, timedelta
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from database.models import Ticket, TicketPriority, TicketStatus, User, UserRole

ACTIVE_STATUSES = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_CLIENT)


def dashboard_kpis(session: Session) -> dict:
    user_row = session.execute(select(
        func.count(User.id),
        func.count(User.id).filter(User.is_active.is_(True)),
        func.count(User.id).filter(User.role == UserRole.CLIENT),
        func.count(User.id).filter(User.role == UserRole.TECHNICIAN),
    )).one()
    ticket_row = session.execute(select(
        func.count(Ticket.id),
        *[func.count(Ticket.id).filter(Ticket.status == status) for status in (TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_CLIENT, TicketStatus.RESOLVED, TicketStatus.CLOSED)],
        func.count(Ticket.id).filter(Ticket.priority == TicketPriority.CRITICAL),
        func.count(Ticket.id).filter(Ticket.assigned_technician_id.is_(None)),
        func.avg(func.extract("epoch", Ticket.resolved_at - Ticket.created_at) / 3600).filter(Ticket.resolved_at.is_not(None)),
    )).one()
    keys = ("total_tickets", "open_tickets", "in_progress_tickets", "waiting_client_tickets", "resolved_tickets", "closed_tickets", "critical_tickets", "unassigned_tickets", "average_resolution_time_hours")
    result = dict(zip(keys, ticket_row, strict=True))
    result.update(dict(zip(("total_users", "active_users", "total_clients", "total_technicians"), user_row, strict=True)))
    result["average_resolution_time_hours"] = round(float(result["average_resolution_time_hours"]), 2) if result["average_resolution_time_hours"] is not None else None
    return result


def distributions(session: Session, column) -> list[dict]:
    return [{"name": value.value, "value": int(count)} for value, count in session.execute(select(column, func.count(Ticket.id)).group_by(column)).all()]


def technician_workload(session: Session) -> list[dict]:
    rows = session.execute(select(
        User.public_id, User.first_name, User.last_name, User.email, User.is_active,
        func.count(Ticket.id).filter(Ticket.status.in_(ACTIVE_STATUSES)),
        func.count(Ticket.id).filter(Ticket.status == TicketStatus.IN_PROGRESS),
        func.count(Ticket.id).filter(Ticket.priority == TicketPriority.CRITICAL, Ticket.status.in_(ACTIVE_STATUSES)),
        func.count(Ticket.id).filter(Ticket.status == TicketStatus.RESOLVED),
    ).outerjoin(Ticket, Ticket.assigned_technician_id == User.id).where(User.role == UserRole.TECHNICIAN).group_by(User.id).order_by(User.last_name, User.first_name)).all()
    return [{"technician_public_id": r[0], "technician_name": f"{r[1]} {r[2]}", "email": r[3], "is_active": r[4], "active_tickets": int(r[5]), "in_progress_tickets": int(r[6]), "critical_tickets": int(r[7]), "resolved_tickets": int(r[8])} for r in rows]


def ticket_trend(session: Session, days: int) -> list[dict]:
    start = datetime.now(UTC) - timedelta(days=days - 1)
    points: dict[str, dict] = {}
    for field, label in ((Ticket.created_at, "created"), (Ticket.resolved_at, "resolved"), (Ticket.closed_at, "closed")):
        rows = session.execute(select(func.date(field), func.count(Ticket.id)).where(field.is_not(None), field >= start).group_by(func.date(field)).order_by(func.date(field))).all()
        for day, count in rows:
            key = str(day)
            points.setdefault(key, {"date": key, "created": 0, "resolved": 0, "closed": 0})[label] = int(count)
    return [points[key] for key in sorted(points)]
