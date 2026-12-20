"""Routes de lecture des articles Sage réservées au support."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_db, require_technician_or_admin
from apps.backend.app.schemas.sage_article import (
    SageArticleListResponse,
    SageArticleRead,
)
from apps.backend.app.services import sage_article_service
from database.models import User


router = APIRouter(prefix="/sage-articles", tags=["Sage Articles"])
DatabaseSession = Annotated[Session, Depends(get_db)]
ArticleReader = Annotated[User, Depends(require_technician_or_admin)]
Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]


@router.get("/search", response_model=SageArticleListResponse)
def search_articles(
    db: DatabaseSession,
    _reader: ArticleReader,
    q: Annotated[str, Query(min_length=1)],
    page: Page = 1,
    page_size: PageSize = 20,
    produit: str | None = None,
) -> SageArticleListResponse:
    return sage_article_service.search_sage_articles(
        db,
        query=q,
        page=page,
        page_size=page_size,
        produit=produit,
    )


@router.get("", response_model=SageArticleListResponse)
def list_articles(
    db: DatabaseSession,
    _reader: ArticleReader,
    page: Page = 1,
    page_size: PageSize = 20,
    produit: str | None = None,
    type_document: str | None = None,
    search: str | None = None,
) -> SageArticleListResponse:
    return sage_article_service.list_sage_articles(
        db,
        page=page,
        page_size=page_size,
        produit=produit,
        type_document=type_document,
        search=search,
    )


@router.get("/{article_uid}", response_model=SageArticleRead)
def get_article(article_uid: str, db: DatabaseSession, _reader: ArticleReader) -> SageArticleRead:
    return sage_article_service.get_sage_article(db, article_uid)
