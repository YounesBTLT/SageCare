"""Base déclarative commune aux modèles SQLAlchemy."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base de tous les modèles persistés par Alembic."""
