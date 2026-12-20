"""Vérifie la connexion SQLAlchemy et l'état de sage_articles."""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.session import engine  # noqa: E402


def main() -> int:
    """Exécute des requêtes non destructives et retourne leur statut."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            identity = connection.execute(
                text(
                    "SELECT current_database(), current_user, "
                    "current_setting('server_version')"
                )
            ).one()
            article_count = connection.execute(
                text("SELECT COUNT(*) FROM sage_articles")
            ).scalar_one()

        print("Connexion PostgreSQL réussie.")
        print(f"Base courante : {identity[0]}")
        print(f"Utilisateur courant : {identity[1]}")
        print(f"Version PostgreSQL : {identity[2]}")
        print(f"Lignes dans sage_articles : {article_count}")
        return 0
    except (SQLAlchemyError, RuntimeError) as error:
        print(f"Échec de la connexion PostgreSQL : {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
