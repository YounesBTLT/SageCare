"""Contrats publics de l'administration SageCare."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel
from database.models.enums import TicketPriority, TicketStatus, UserRole


class UserRoleUpdate(BaseModel):
    role: UserRole


class CountPoint(BaseModel):
    name: str
    value: int


class TrendPoint(BaseModel):
    date: str
    created: int
    resolved: int
    closed: int


class TechnicianWorkload(BaseModel):
    technician_public_id: UUID
    technician_name: str
    email: str
    is_active: bool
    active_tickets: int
    in_progress_tickets: int
    critical_tickets: int
    resolved_tickets: int


class AdminDashboardKpis(BaseModel):
    total_users: int
    active_users: int
    total_clients: int
    total_technicians: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    waiting_client_tickets: int
    resolved_tickets: int
    closed_tickets: int
    critical_tickets: int
    unassigned_tickets: int
    average_resolution_time_hours: float | None


class AdminDashboardResponse(BaseModel):
    kpis: AdminDashboardKpis
    status_distribution: list[CountPoint]
    priority_distribution: list[CountPoint]
    ticket_trend: list[TrendPoint]
    technician_workload: list[TechnicianWorkload]
    generated_at: datetime
