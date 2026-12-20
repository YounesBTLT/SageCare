"""Contrats publics des articles Sage."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SageArticleListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    article_uid: str
    probleme: str
    produit: str | None = None
    type_document: str | None = None
    source_url: str
    created_at: datetime
    updated_at: datetime


class SageArticleRead(SageArticleListItem):
    cause_probable: str | None = None
    solution: str | None = None
    etapes_resolution: str | None = None
    mots_cles: str | None = None
    question_possible: str | None = None
    texte_rag: str


class SageArticleListResponse(BaseModel):
    items: list[SageArticleListItem]
    page: int
    page_size: int
    total: int
    total_pages: int
