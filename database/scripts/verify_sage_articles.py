"""Vérifie la qualité des articles Sage persistés dans PostgreSQL."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.session import engine  # noqa: E402


LOGGER = logging.getLogger("sagecare.verify")


METRICS_SQL = text(
    """
    SELECT
        COUNT(*) AS total,
        COUNT(*) FILTER (WHERE solution IS NULL OR BTRIM(solution) = '') AS without_solution,
        COUNT(*) FILTER (WHERE cause_probable IS NULL OR BTRIM(cause_probable) = '') AS without_cause,
        COUNT(*) FILTER (WHERE produit IS NULL OR BTRIM(produit) = '') AS without_product,
        COUNT(*) FILTER (WHERE texte_rag IS NULL OR BTRIM(texte_rag) = '') AS without_texte_rag,
        COUNT(*) FILTER (WHERE article_uid IS NULL OR BTRIM(article_uid) = '') AS without_article_uid,
        COUNT(*) - COUNT(DISTINCT article_uid) AS duplicate_article_uid,
        COUNT(*) - COUNT(DISTINCT source_url) AS duplicate_source_url,
        COUNT(content_hash) - COUNT(DISTINCT content_hash)
            AS duplicate_content_hash,
        MAX(updated_at) AS last_updated_at
    FROM sage_articles
    """
)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    try:
        with engine.connect() as connection:
            metrics = connection.execute(METRICS_SQL).mappings().one()
            latest = connection.execute(
                text(
                    "SELECT article_uid, produit, updated_at FROM sage_articles "
                    "ORDER BY updated_at DESC, id DESC LIMIT 5"
                )
            ).mappings().all()

        labels = {
            "total": "Nombre total d'articles",
            "without_solution": "Articles sans solution",
            "without_cause": "Articles sans cause",
            "without_product": "Articles sans produit",
            "without_texte_rag": "Articles sans texte_rag",
            "without_article_uid": "Articles sans article_uid",
            "duplicate_article_uid": "Doublons article_uid",
            "duplicate_source_url": "Doublons source_url",
            "duplicate_content_hash": "Content hashes dupliqués",
            "last_updated_at": "Dernière mise à jour",
        }
        for key, label in labels.items():
            LOGGER.info("%s : %s", label, metrics[key])
        LOGGER.info("Derniers articles (maximum 5) :")
        for article in latest:
            LOGGER.info(
                "article_uid=%s produit=%s updated_at=%s",
                article["article_uid"],
                article["produit"],
                article["updated_at"],
            )

        blocking = (
            metrics["without_texte_rag"]
            + metrics["without_article_uid"]
            + metrics["duplicate_article_uid"]
            + metrics["duplicate_source_url"]
        )
        if blocking:
            LOGGER.error("Validation bloquante : %s anomalie(s)", blocking)
            return 1
        LOGGER.info("Validation PostgreSQL réussie.")
        return 0
    except SQLAlchemyError:
        LOGGER.exception("Échec de la vérification PostgreSQL")
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
