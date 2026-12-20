"""Routes de supervision du service et de PostgreSQL."""

from __future__ import annotations

import logging
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from apps.backend.app.api.dependencies import get_db
from apps.backend.app.core.config import settings


LOGGER = logging.getLogger("sagecare.health")
router = APIRouter(tags=["Health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "sagecare-api",
        "version": settings.app_version,
    }


@router.get("/health/database")
def database_health(
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
        database_name, current_user = db.execute(
            text("SELECT current_database(), current_user")
        ).one()
        return {
            "status": "ok",
            "database": str(database_name),
            "user": str(current_user),
        }
    except SQLAlchemyError as error:
        LOGGER.exception("PostgreSQL indisponible")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "DATABASE_UNAVAILABLE",
                "message": "Base de données indisponible",
            },
        ) from error


@router.get("/health/rag")
def rag_health() -> dict[str, Any]:
    """Expose l'état RAG sans chemin interne, clé ou contenu documentaire."""
    vector_store = "unavailable"
    embedding_model = "configured"
    collection = "unavailable"
    chunks = 0
    try:
        manifest = json.loads(settings.rag_manifest_path.read_text(encoding="utf-8"))
        compatible = (
            settings.chroma_persist_directory.is_dir()
            and manifest.get("collection_name") == settings.rag_collection_name
            and manifest.get("embedding_model") == settings.embedding_model_name
            and int(manifest.get("embedding_dimension", 0)) == settings.embedding_dimension
        )
        vector_store = "available" if compatible else "incompatible"
        if compatible:
            from apps.backend.app.services.vector_search_service import get_collection

            chroma_collection = get_collection()
            chunks = chroma_collection.count()
            collection = "available" if chunks > 0 else "empty"
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    except Exception:
        LOGGER.exception("Échec du contrôle de santé ChromaDB")
    return {
        "status": "ok" if settings.rag_enabled and vector_store == "available" and settings.llm_configured else "degraded",
        "rag_enabled": settings.rag_enabled,
        "vector_store": vector_store,
        "collection": collection,
        "chunks": chunks,
        "embedding_model": embedding_model,
        "llm_provider": settings.llm_provider,
        "llm_configured": settings.llm_configured,
    }
