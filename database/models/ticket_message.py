"""Message public ou note interne d'un ticket."""

from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import BigInteger, Boolean, DateTime, Enum as SqlEnum, ForeignKey, Index, Text, UniqueConstraint, Uuid, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
from database.models.enums import TicketMessageType


class TicketMessage(Base):
    __tablename__ = "ticket_messages"
    __table_args__ = (
        UniqueConstraint("public_id", name="uq_ticket_messages_public_id"),
        Index("ix_ticket_messages_ticket_id", "ticket_id"),
        Index("ix_ticket_messages_author_id", "author_id"),
        Index("ix_ticket_messages_message_type", "message_type"),
        Index("ix_ticket_messages_created_at", "created_at"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    public_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), default=uuid4, nullable=False)
    ticket_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tickets.id", ondelete="RESTRICT"), nullable=False)
    author_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    message_type: Mapped[TicketMessageType] = mapped_column(SqlEnum(TicketMessageType, name="ticket_message_type", values_callable=lambda e: [x.value for x in e]), nullable=False, default=TicketMessageType.PUBLIC, server_default=TicketMessageType.PUBLIC.value)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    ticket = relationship("Ticket", back_populates="messages")
    author = relationship("User", back_populates="ticket_messages")
    attachments = relationship("TicketAttachment", back_populates="message")
