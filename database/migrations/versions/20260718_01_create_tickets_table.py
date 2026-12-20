"""Create tickets table.

Revision ID: 20260718_01
Revises: c18869aa5178
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260718_01"
down_revision = "c18869aa5178"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ticket_status = postgresql.ENUM("open", "in_progress", "waiting_client", "resolved", "closed", "cancelled", name="ticket_status")
    ticket_priority = postgresql.ENUM("low", "medium", "high", "critical", name="ticket_priority")
    op.execute(sa.schema.CreateSequence(sa.Sequence("ticket_reference_seq")))
    op.create_table(
        "tickets",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(30), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", ticket_status, server_default="open", nullable=False),
        sa.Column("priority", ticket_priority, server_default="medium", nullable=False),
        sa.Column("category", sa.String(100)),
        sa.Column("product", sa.String(255)),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.Column("assigned_technician_id", sa.BigInteger()),
        sa.Column("resolution_summary", sa.Text()),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["users.id"], name="fk_tickets_client_id_users", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["assigned_technician_id"], ["users.id"], name="fk_tickets_assigned_technician_id_users", ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_tickets"),
        sa.UniqueConstraint("public_id", name="uq_tickets_public_id"),
        sa.UniqueConstraint("reference", name="uq_tickets_reference"),
    )
    for column in ("status", "priority", "category", "client_id", "assigned_technician_id", "created_at"):
        op.create_index(f"ix_tickets_{column}", "tickets", [column])


def downgrade() -> None:
    for column in reversed(("status", "priority", "category", "client_id", "assigned_technician_id", "created_at")):
        op.drop_index(f"ix_tickets_{column}", table_name="tickets")
    op.drop_table("tickets")
    op.execute(sa.schema.DropSequence(sa.Sequence("ticket_reference_seq")))
    sa.Enum(name="ticket_priority").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="ticket_status").drop(op.get_bind(), checkfirst=True)
