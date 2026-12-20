"""Piste d'audit immuable des tickets."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4
from sqlalchemy import BigInteger, Boolean, DateTime, Enum as SqlEnum, ForeignKey, Index, String, Text, UniqueConstraint, Uuid, false, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
from database.models.enums import TicketHistoryEventType


class TicketHistory(Base):
    __tablename__ = "ticket_history"
    __table_args__ = (
        UniqueConstraint("public_id", name="uq_ticket_history_public_id"),
        Index("ix_ticket_history_ticket_id", "ticket_id"),
        Index("ix_ticket_history_actor_id", "actor_id"),
        Index("ix_ticket_history_event_type", "event_type"),
        Index("ix_ticket_history_is_public", "is_public"),
        Index("ix_ticket_history_created_at", "created_at"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    public_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), default=uuid4, nullable=False)
    ticket_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tickets.id", ondelete="RESTRICT"), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"))
    event_type: Mapped[TicketHistoryEventType] = mapped_column(SqlEnum(TicketHistoryEventType, name="ticket_history_event_type", values_callable=lambda e: [x.value for x in e]), nullable=False)
    field_name: Mapped[str | None] = mapped_column(String(100))
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)
    event_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB)
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ticket = relationship("Ticket", back_populates="history_entries")
    actor = relationship("User", back_populates="ticket_history_actions")
