"""Modèle SQLAlchemy des articles de la base de connaissances Sage."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class SageArticle(Base):
    """Article RAG Sage persisté dans PostgreSQL."""

    __tablename__ = "sage_articles"
    __table_args__ = (
        UniqueConstraint("article_uid", name="uq_sage_articles_article_uid"),
        UniqueConstraint("source_url", name="uq_sage_articles_source_url"),
        Index("ix_sage_articles_produit", "produit"),
        Index("ix_sage_articles_content_hash", "content_hash"),
        Index("ix_sage_articles_type_document", "type_document"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    article_uid: Mapped[str] = mapped_column(String(100), nullable=False)
    probleme: Mapped[str] = mapped_column(Text, nullable=False)
    produit: Mapped[str | None] = mapped_column(String(255))
    cause_probable: Mapped[str | None] = mapped_column(Text)
    solution: Mapped[str | None] = mapped_column(Text)
    etapes_resolution: Mapped[str | None] = mapped_column(Text)
    mots_cles: Mapped[str | None] = mapped_column(Text)
    question_possible: Mapped[str | None] = mapped_column(Text)
    type_document: Mapped[str | None] = mapped_column(String(100))
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    texte_rag: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
