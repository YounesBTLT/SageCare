"""Ticket de support SageCare."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, DateTime, Enum as SqlEnum, ForeignKey, Index, Sequence, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from database.models.enums import TicketPriority, TicketStatus


ticket_reference_sequence = Sequence("ticket_reference_seq")


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        UniqueConstraint("public_id", name="uq_tickets_public_id"),
        UniqueConstraint("reference", name="uq_tickets_reference"),
        Index("ix_tickets_status", "status"),
        Index("ix_tickets_priority", "priority"),
        Index("ix_tickets_category", "category"),
        Index("ix_tickets_client_id", "client_id"),
        Index("ix_tickets_assigned_technician_id", "assigned_technician_id"),
        Index("ix_tickets_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    public_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), default=uuid4, nullable=False)
    reference: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TicketStatus] = mapped_column(
        SqlEnum(TicketStatus, name="ticket_status", values_callable=lambda e: [x.value for x in e]),
        nullable=False, default=TicketStatus.OPEN, server_default=TicketStatus.OPEN.value,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        SqlEnum(TicketPriority, name="ticket_priority", values_callable=lambda e: [x.value for x in e]),
        nullable=False, default=TicketPriority.MEDIUM, server_default=TicketPriority.MEDIUM.value,
    )
    category: Mapped[str | None] = mapped_column(String(100))
    product: Mapped[str | None] = mapped_column(String(255))
    client_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    assigned_technician_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"))
    resolution_summary: Mapped[str | None] = mapped_column(Text)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    client = relationship("User", foreign_keys=[client_id], back_populates="client_tickets")
    assigned_technician = relationship("User", foreign_keys=[assigned_technician_id], back_populates="assigned_tickets")
    messages = relationship("TicketMessage", back_populates="ticket", order_by="TicketMessage.created_at")
    history_entries = relationship("TicketHistory", back_populates="ticket", order_by="TicketHistory.created_at")
    attachments = relationship("TicketAttachment", back_populates="ticket")
    notifications = relationship("Notification", back_populates="ticket")
