"""Métadonnées d'une pièce jointe stockée hors PostgreSQL."""

from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import BigInteger, Boolean, DateTime, Enum as SqlEnum, ForeignKey, Index, String, Text, UniqueConstraint, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
from database.models.enums import AttachmentVisibility


class TicketAttachment(Base):
    __tablename__ = "ticket_attachments"
    __table_args__ = (
        UniqueConstraint("public_id", name="uq_ticket_attachments_public_id"),
        UniqueConstraint("stored_filename", name="uq_ticket_attachments_stored_filename"),
        UniqueConstraint("storage_path", name="uq_ticket_attachments_storage_path"),
        Index("ix_ticket_attachments_ticket_id", "ticket_id"),
        Index("ix_ticket_attachments_message_id", "message_id"),
        Index("ix_ticket_attachments_uploaded_by_id", "uploaded_by_id"),
        Index("ix_ticket_attachments_visibility", "visibility"),
        Index("ix_ticket_attachments_sha256", "sha256"),
        Index("ix_ticket_attachments_is_active", "is_active"),
        Index("ix_ticket_attachments_created_at", "created_at"),
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    public_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), default=uuid4, nullable=False)
    ticket_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tickets.id", ondelete="RESTRICT"), nullable=False)
    message_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ticket_messages.id", ondelete="RESTRICT"))
    uploaded_by_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    visibility: Mapped[AttachmentVisibility] = mapped_column(SqlEnum(AttachmentVisibility, name="attachment_visibility", values_callable=lambda e: [x.value for x in e]), nullable=False, default=AttachmentVisibility.PUBLIC, server_default=AttachmentVisibility.PUBLIC.value)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(150), nullable=False)
    extension: Mapped[str | None] = mapped_column(String(20))
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ticket = relationship("Ticket", back_populates="attachments")
    message = relationship("TicketMessage", back_populates="attachments")
    uploaded_by = relationship("User", back_populates="uploaded_attachments")

    @property
    def message_public_id(self):
        return self.message.public_id if self.message is not None else None
