"""Requêtes SQLAlchemy 2.x en lecture seule sur les articles Sage."""

from __future__ import annotations

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from database.models import SageArticle


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _apply_filters(
    statement: Select,
    *,
    produit: str | None = None,
    type_document: str | None = None,
    search: str | None = None,
) -> Select:
    if produit:
        statement = statement.where(SageArticle.produit == produit.strip())
    if type_document:
        statement = statement.where(
            SageArticle.type_document == type_document.strip()
        )
    if search and search.strip():
        pattern = f"%{_escape_like(search.strip())}%"
        statement = statement.where(
            or_(
                SageArticle.probleme.ilike(pattern, escape="\\"),
                SageArticle.solution.ilike(pattern, escape="\\"),
                SageArticle.cause_probable.ilike(pattern, escape="\\"),
                SageArticle.produit.ilike(pattern, escape="\\"),
                SageArticle.mots_cles.ilike(pattern, escape="\\"),
            )
        )
    return statement


def count_articles(
    session: Session,
    *,
    produit: str | None = None,
    type_document: str | None = None,
    search: str | None = None,
) -> int:
    statement = _apply_filters(
        select(func.count()).select_from(SageArticle),
        produit=produit,
        type_document=type_document,
        search=search,
    )
    return int(session.execute(statement).scalar_one())


def list_articles(
    session: Session,
    *,
    offset: int,
    limit: int,
    produit: str | None = None,
    type_document: str | None = None,
    search: str | None = None,
) -> list[SageArticle]:
    statement = _apply_filters(
        select(SageArticle),
        produit=produit,
        type_document=type_document,
        search=search,
    )
    statement = (
        statement.order_by(SageArticle.updated_at.desc(), SageArticle.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(session.execute(statement).scalars().all())


def get_article_by_uid(session: Session, article_uid: str) -> SageArticle | None:
    statement = select(SageArticle).where(SageArticle.article_uid == article_uid)
    return session.execute(statement).scalar_one_or_none()


def search_articles(
    session: Session,
    *,
    query: str,
    offset: int,
    limit: int,
    produit: str | None = None,
) -> list[SageArticle]:
    return list_articles(
        session,
        offset=offset,
        limit=limit,
        produit=produit,
        search=query,
    )
