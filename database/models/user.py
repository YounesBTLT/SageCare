"""Modèle SQLAlchemy des utilisateurs SageCare."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum as SqlEnum,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
    true,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base
from database.models.enums import UserRole


class User(Base):
    """Identité locale prête pour une future authentification."""

    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("public_id", name="uq_users_public_id"),
        UniqueConstraint("email", name="uq_users_email"),
        Index("ix_users_role", "role"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    public_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False, default=uuid4
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SqlEnum(
            UserRole,
            name="user_role",
            values_callable=lambda enum: [member.value for member in enum],
            validate_strings=True,
        ),
        nullable=False,
        default=UserRole.CLIENT,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    refresh_tokens = relationship(
        "RefreshToken", back_populates="user", cascade="all, delete-orphan"
    )
    client_tickets = relationship(
        "Ticket", foreign_keys="Ticket.client_id", back_populates="client"
    )
    assigned_tickets = relationship(
        "Ticket", foreign_keys="Ticket.assigned_technician_id", back_populates="assigned_technician"
    )
    ticket_messages = relationship("TicketMessage", back_populates="author")
    ticket_history_actions = relationship("TicketHistory", back_populates="actor")
    uploaded_attachments = relationship("TicketAttachment", back_populates="uploaded_by")
    notifications_received = relationship("Notification", foreign_keys="Notification.recipient_id", back_populates="recipient")
    notifications_triggered = relationship("Notification", foreign_keys="Notification.actor_id", back_populates="actor")
