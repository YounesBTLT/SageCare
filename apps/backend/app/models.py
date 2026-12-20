"""Compatibilité avec l'ancien prototype ; modèle canonique dans database.models."""

from database.models import SageArticle

# Alias conservé temporairement pour les scripts historiques du prototype.
KnowledgeArticle = SageArticle

__all__ = ["KnowledgeArticle", "SageArticle"]
