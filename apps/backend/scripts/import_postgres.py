"""Compatibilité : délègue l'import au script PostgreSQL canonique.

La création et l'évolution du schéma restent exclusivement gérées par Alembic.
"""

from __future__ import annotations

from database.scripts.import_sage_articles import main


if __name__ == "__main__":
    raise SystemExit(main())
