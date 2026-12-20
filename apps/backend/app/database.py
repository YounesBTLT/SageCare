"""Compatibilité avec l'ancien prototype ; utiliser api.dependencies."""

from apps.backend.app.api.dependencies import get_db
from database.base import Base
from database.session import SessionLocal, engine

__all__ = ["Base", "SessionLocal", "engine", "get_db"]
