from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import KnowledgeArticle
from app.schemas import (
    KnowledgeArticleResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
)
from app.services.rag_service import search_knowledge


router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


@router.get("/articles", response_model=list[KnowledgeArticleResponse])
def list_articles(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    produit: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(KnowledgeArticle)
    if produit:
        query = query.filter(KnowledgeArticle.produit.ilike(f"%{produit}%"))

    offset = (page - 1) * limit
    return (
        query.order_by(KnowledgeArticle.created_at.desc(), KnowledgeArticle.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get("/articles/{article_id}", response_model=KnowledgeArticleResponse)
def get_article(article_id: str, db: Session = Depends(get_db)):
    article = db.get(KnowledgeArticle, article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="Article introuvable")
    return article


@router.post("/search", response_model=KnowledgeSearchResponse)
def search_articles(payload: KnowledgeSearchRequest):
    try:
        results = search_knowledge(payload.question, payload.top_k)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {
        "question": payload.question,
        "top_k": payload.top_k,
        "results": results,
    }


@router.get("/products")
def list_products(db: Session = Depends(get_db)):
    rows = (
        db.query(KnowledgeArticle.produit)
        .filter(KnowledgeArticle.produit.isnot(None))
        .distinct()
        .order_by(KnowledgeArticle.produit.asc())
        .all()
    )
    return {"products": [row[0] for row in rows]}


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    total = db.query(func.count(KnowledgeArticle.id)).scalar() or 0

    by_product = (
        db.query(KnowledgeArticle.produit, func.count(KnowledgeArticle.id))
        .group_by(KnowledgeArticle.produit)
        .order_by(func.count(KnowledgeArticle.id).desc())
        .all()
    )

    by_type = (
        db.query(KnowledgeArticle.type_document, func.count(KnowledgeArticle.id))
        .group_by(KnowledgeArticle.type_document)
        .order_by(func.count(KnowledgeArticle.id).desc())
        .all()
    )

    return {
        "total_articles": total,
        "articles_by_product": {product or "Non précisé": count for product, count in by_product},
        "articles_by_type_document": {
            type_document or "Non précisé": count for type_document, count in by_type
        },
    }
