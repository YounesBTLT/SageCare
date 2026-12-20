"""Orchestration des agrégations administratives."""

from datetime import UTC, datetime
from sqlalchemy.orm import Session
from apps.backend.app.repositories import admin_repository
from apps.backend.app.schemas.admin import AdminDashboardResponse
from database.models import Ticket


def get_dashboard(session: Session, *, days: int = 30) -> AdminDashboardResponse:
    return AdminDashboardResponse(
        kpis=admin_repository.dashboard_kpis(session),
        status_distribution=admin_repository.distributions(session, Ticket.status),
        priority_distribution=admin_repository.distributions(session, Ticket.priority),
        ticket_trend=admin_repository.ticket_trend(session, days),
        technician_workload=admin_repository.technician_workload(session),
        generated_at=datetime.now(UTC),
    )
