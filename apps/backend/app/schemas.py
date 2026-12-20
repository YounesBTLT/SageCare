from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class KnowledgeArticleResponse(BaseModel):
    id: str
    probleme: str
    produit: str
    cause_probable: str | None = None
    solution: str
    etapes_resolution: str | None = None
    mots_cles: str | None = None
    question_possible: str | None = None
    type_document: str | None = None
    source_url: str | None = None
    texte_rag: str
    created_at: datetime

    model_config = {"from_attributes": True}


class KnowledgeSearchRequest(BaseModel):
    question: str = Field(..., min_length=2, description="Question utilisateur")
    top_k: int = Field(default=3, ge=1, le=20, description="Nombre de résultats")


class KnowledgeSearchResult(BaseModel):
    document: str
    metadata: dict[str, Any]
    distance: float | None = None
    score: float | None = None


class KnowledgeSearchResponse(BaseModel):
    question: str
    top_k: int
    results: list[KnowledgeSearchResult]
