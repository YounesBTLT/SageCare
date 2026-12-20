"""Create notifications table. Revision ID: 20260718_04; Revises: 20260718_03."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="20260718_04"; down_revision="20260718_03"; branch_labels=None; depends_on=None

def upgrade():
    enum = postgresql.ENUM("ticket_created","ticket_assigned","ticket_reassigned","ticket_status_changed","ticket_message_received","ticket_internal_event","ticket_resolved","ticket_closed","ticket_reopened","attachment_added","critical_ticket", name="notification_type", create_type=False)
    enum.create(op.get_bind(), checkfirst=True)
    op.create_table("notifications",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False), sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_id", sa.BigInteger(), nullable=False), sa.Column("actor_id", sa.BigInteger()), sa.Column("notification_type", enum, nullable=False),
        sa.Column("title", sa.String(255), nullable=False), sa.Column("message", sa.Text(), nullable=False), sa.Column("entity_type", sa.String(50)), sa.Column("entity_public_id", sa.Uuid()), sa.Column("ticket_id", sa.BigInteger()),
        sa.Column("is_read", sa.Boolean(), server_default=sa.false(), nullable=False), sa.Column("read_at", sa.DateTime(timezone=True)), sa.Column("is_archived", sa.Boolean(), server_default=sa.false(), nullable=False), sa.Column("archived_at", sa.DateTime(timezone=True)), sa.Column("metadata", postgresql.JSONB()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["recipient_id"],["users.id"],name="fk_notifications_recipient_id_users",ondelete="RESTRICT"), sa.ForeignKeyConstraint(["actor_id"],["users.id"],name="fk_notifications_actor_id_users",ondelete="RESTRICT"), sa.ForeignKeyConstraint(["ticket_id"],["tickets.id"],name="fk_notifications_ticket_id_tickets",ondelete="RESTRICT"), sa.PrimaryKeyConstraint("id",name="pk_notifications"), sa.UniqueConstraint("public_id",name="uq_notifications_public_id"))
    for column in ("public_id","recipient_id","actor_id","notification_type","entity_type","entity_public_id","ticket_id","is_read","is_archived","created_at"): op.create_index(f"ix_notifications_{column}","notifications",[column])
    op.create_index("ix_notifications_recipient_read_archived","notifications",["recipient_id","is_read","is_archived"])

def downgrade():
    op.drop_table("notifications")
    postgresql.ENUM(name="notification_type").drop(op.get_bind(),checkfirst=True)
