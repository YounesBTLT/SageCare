"""Create ticket attachments table.

Revision ID: 20260718_03
Revises: 20260718_02
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260718_03"
down_revision = "20260718_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE ticket_history_event_type ADD VALUE IF NOT EXISTS 'attachment_added'")
    op.execute("ALTER TYPE ticket_history_event_type ADD VALUE IF NOT EXISTS 'attachment_deactivated'")
    visibility = postgresql.ENUM("public", "internal", name="attachment_visibility")
    op.create_table(
        "ticket_attachments",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.BigInteger(), nullable=False),
        sa.Column("message_id", sa.BigInteger()),
        sa.Column("uploaded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("visibility", visibility, server_default="public", nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("stored_filename", sa.String(255), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column("mime_type", sa.String(150), nullable=False),
        sa.Column("extension", sa.String(20)),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], name="fk_ticket_attachments_ticket_id_tickets", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["message_id"], ["ticket_messages.id"], name="fk_ticket_attachments_message_id_ticket_messages", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], name="fk_ticket_attachments_uploaded_by_id_users", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_ticket_attachments"),
        sa.UniqueConstraint("public_id", name="uq_ticket_attachments_public_id"),
        sa.UniqueConstraint("stored_filename", name="uq_ticket_attachments_stored_filename"),
        sa.UniqueConstraint("storage_path", name="uq_ticket_attachments_storage_path"),
    )
    for column in ("ticket_id", "message_id", "uploaded_by_id", "visibility", "sha256", "is_active", "created_at"):
        op.create_index(f"ix_ticket_attachments_{column}", "ticket_attachments", [column])


def downgrade() -> None:
    for column in reversed(("ticket_id", "message_id", "uploaded_by_id", "visibility", "sha256", "is_active", "created_at")):
        op.drop_index(f"ix_ticket_attachments_{column}", table_name="ticket_attachments")
    op.drop_table("ticket_attachments")
    sa.Enum(name="attachment_visibility").drop(op.get_bind(), checkfirst=True)
    # PostgreSQL ne permet pas de retirer sûrement une valeur d'Enum sans recréer
    # le type. Les deux valeurs d'audit, inoffensives sans table attachment, restent.
