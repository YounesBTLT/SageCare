"""Create the sage_articles table.

Revision ID: 20260716_01
Revises:
Create Date: 2026-07-16
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260716_01"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sage_articles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("article_uid", sa.String(length=100), nullable=False),
        sa.Column("probleme", sa.Text(), nullable=False),
        sa.Column("produit", sa.String(length=255), nullable=True),
        sa.Column("cause_probable", sa.Text(), nullable=True),
        sa.Column("solution", sa.Text(), nullable=True),
        sa.Column("etapes_resolution", sa.Text(), nullable=True),
        sa.Column("mots_cles", sa.Text(), nullable=True),
        sa.Column("question_possible", sa.Text(), nullable=True),
        sa.Column("type_document", sa.String(length=100), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("texte_rag", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_sage_articles"),
        sa.UniqueConstraint("article_uid", name="uq_sage_articles_article_uid"),
        sa.UniqueConstraint("source_url", name="uq_sage_articles_source_url"),
    )
    op.create_index("ix_sage_articles_content_hash", "sage_articles", ["content_hash"], unique=False)
    op.create_index("ix_sage_articles_produit", "sage_articles", ["produit"], unique=False)
    op.create_index("ix_sage_articles_type_document", "sage_articles", ["type_document"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_sage_articles_type_document", table_name="sage_articles")
    op.drop_index("ix_sage_articles_produit", table_name="sage_articles")
    op.drop_index("ix_sage_articles_content_hash", table_name="sage_articles")
    op.drop_table("sage_articles")
