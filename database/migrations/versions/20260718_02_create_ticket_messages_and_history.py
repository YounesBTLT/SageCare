"""Create ticket messages and history.

Revision ID: 20260718_02
Revises: 20260718_01
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260718_02"
down_revision = "20260718_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    message_type = postgresql.ENUM("public", "internal_note", "system", name="ticket_message_type")
    history_type = postgresql.ENUM("created", "updated", "assigned", "reassigned", "status_changed", "priority_changed", "resolved", "closed", "reopened", "cancelled", "message_added", "internal_note_added", name="ticket_history_event_type")
    op.create_table(
        "ticket_messages",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.BigInteger(), nullable=False),
        sa.Column("author_id", sa.BigInteger(), nullable=False),
        sa.Column("message_type", message_type, server_default="public", nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("is_edited", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("edited_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], name="fk_ticket_messages_ticket_id_tickets", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], name="fk_ticket_messages_author_id_users", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_ticket_messages"),
        sa.UniqueConstraint("public_id", name="uq_ticket_messages_public_id"),
    )
    for column in ("ticket_id", "author_id", "message_type", "created_at"):
        op.create_index(f"ix_ticket_messages_{column}", "ticket_messages", [column])
    op.create_table(
        "ticket_history",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.BigInteger(), nullable=False),
        sa.Column("actor_id", sa.BigInteger()),
        sa.Column("event_type", history_type, nullable=False),
        sa.Column("field_name", sa.String(100)),
        sa.Column("old_value", sa.Text()),
        sa.Column("new_value", sa.Text()),
        sa.Column("metadata", postgresql.JSONB()),
        sa.Column("is_public", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], name="fk_ticket_history_ticket_id_tickets", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_ticket_history_actor_id_users", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_ticket_history"),
        sa.UniqueConstraint("public_id", name="uq_ticket_history_public_id"),
    )
    for column in ("ticket_id", "actor_id", "event_type", "is_public", "created_at"):
        op.create_index(f"ix_ticket_history_{column}", "ticket_history", [column])


def downgrade() -> None:
    for column in reversed(("ticket_id", "actor_id", "event_type", "is_public", "created_at")):
        op.drop_index(f"ix_ticket_history_{column}", table_name="ticket_history")
    op.drop_table("ticket_history")
    for column in reversed(("ticket_id", "author_id", "message_type", "created_at")):
        op.drop_index(f"ix_ticket_messages_{column}", table_name="ticket_messages")
    op.drop_table("ticket_messages")
    sa.Enum(name="ticket_history_event_type").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="ticket_message_type").drop(op.get_bind(), checkfirst=True)
