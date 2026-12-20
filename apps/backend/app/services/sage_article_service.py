"""Logique applicative de consultation des articles Sage."""

from __future__ import annotations

from math import ceil

from sqlalchemy.orm import Session

from apps.backend.app.core.exceptions import SageArticleNotFoundError
from apps.backend.app.repositories import sage_article_repository as repository
from apps.backend.app.schemas.sage_article import SageArticleListResponse
from database.models import SageArticle


MIN_PAGE_SIZE = 1
MAX_PAGE_SIZE = 100


def _validate_pagination(page: int, page_size: int) -> None:
    if page < 1:
        raise ValueError("page doit être supérieur ou égal à 1")
    if not MIN_PAGE_SIZE <= page_size <= MAX_PAGE_SIZE:
        raise ValueError("page_size doit être compris entre 1 et 100")


def list_sage_articles(
    session: Session,
    *,
    page: int,
    page_size: int,
    produit: str | None = None,
    type_document: str | None = None,
    search: str | None = None,
) -> SageArticleListResponse:
    _validate_pagination(page, page_size)
    total = repository.count_articles(
        session,
        produit=produit,
        type_document=type_document,
        search=search,
    )
    items = repository.list_articles(
        session,
        offset=(page - 1) * page_size,
        limit=page_size,
        produit=produit,
        type_document=type_document,
        search=search,
    )
    return SageArticleListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=ceil(total / page_size) if total else 0,
    )


def get_sage_article(session: Session, article_uid: str) -> SageArticle:
    article = repository.get_article_by_uid(session, article_uid)
    if article is None:
        raise SageArticleNotFoundError(article_uid)
    return article


def search_sage_articles(
    session: Session,
    *,
    query: str,
    page: int,
    page_size: int,
    produit: str | None = None,
) -> SageArticleListResponse:
    return list_sage_articles(
        session,
        page=page,
        page_size=page_size,
        produit=produit,
        search=query,
    )
