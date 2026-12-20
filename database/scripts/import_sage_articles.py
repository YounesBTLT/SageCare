"""Importe de manière idempotente le dataset RAG dans PostgreSQL."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.python.paths import RAG_DATASET_FILE  # noqa: E402
from database.models import SageArticle  # noqa: E402
from database.session import DATABASE_URL, SessionLocal  # noqa: E402


LOGGER = logging.getLogger("sagecare.import")
REPORTS_DIR = PROJECT_ROOT / "database" / "reports"
REQUIRED_COLUMNS = {"id", "probleme", "source_url", "texte_rag"}
CONTENT_FIELDS = (
    "probleme",
    "produit",
    "cause_probable",
    "solution",
    "etapes_resolution",
    "mots_cles",
    "question_possible",
    "type_document",
    "source_url",
    "texte_rag",
)
OPTIONAL_FIELDS = tuple(field for field in CONTENT_FIELDS if field not in REQUIRED_COLUMNS)
MAX_REJECTIONS_IN_REPORT = 100


@dataclass
class ImportCounters:
    total: int = 0
    valid: int = 0
    rejected: int = 0
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0


def clean_value(value: Any) -> str | None:
    """Convertit une valeur CSV en texte utile ou en ``None``."""
    if value is None or pd.isna(value):
        return None
    cleaned = str(value).strip()
    return cleaned or None


def normalize_source_url(url: str) -> str:
    """Normalise une URL de comparaison sans retirer ses paramètres métier."""
    compact = "".join(url.split())
    parsed = urlsplit(compact)
    normalized_path = parsed.path.rstrip("/") or parsed.path
    return urlunsplit(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            normalized_path,
            parsed.query,
            "",
        )
    )


def calculate_content_hash(article: dict[str, Any]) -> str:
    """Calcule un SHA-256 déterministe sur les champs fonctionnels."""
    normalized = {
        field: clean_value(article.get(field)) or "" for field in CONTENT_FIELDS
    }
    payload = json.dumps(
        normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def batched(items: list[dict[str, Any]], size: int) -> Iterable[list[dict[str, Any]]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


def prepare_rows(
    dataframe: pd.DataFrame, verbose: bool
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Nettoie et valide les lignes sans inventer de contenu."""
    prepared: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    seen_uids: set[str] = set()
    seen_urls: set[str] = set()

    for index, raw_row in dataframe.iterrows():
        row_number = int(index) + 2
        article = {field: clean_value(raw_row.get(field)) for field in CONTENT_FIELDS}
        article_uid = clean_value(raw_row.get("id"))
        if article["source_url"]:
            article["source_url"] = normalize_source_url(article["source_url"])

        missing = [
            label
            for label, value in (
                ("id", article_uid),
                ("probleme", article["probleme"]),
                ("source_url", article["source_url"]),
                ("texte_rag", article["texte_rag"]),
            )
            if not value
        ]
        reason: str | None = None
        if missing:
            reason = f"Champs obligatoires vides : {', '.join(missing)}"
        elif article_uid in seen_uids:
            reason = "article_uid dupliqué dans le fichier source"
        elif article["source_url"] in seen_urls:
            reason = "source_url dupliquée dans le fichier source"

        if reason:
            rejection = {
                "row": row_number,
                "article_uid": article_uid,
                "reason": reason,
            }
            rejected.append(rejection)
            if verbose:
                LOGGER.warning("Ligne %s rejetée : %s", row_number, reason)
            continue

        assert article_uid is not None
        assert article["source_url"] is not None
        seen_uids.add(article_uid)
        seen_urls.add(article["source_url"])
        article["article_uid"] = article_uid
        article["content_hash"] = calculate_content_hash(article)
        prepared.append(article)

    return prepared, rejected


def classify_rows(
    session: Any, rows: list[dict[str, Any]], verbose: bool
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Distingue insertions, mises à jour, inchangés et conflits URL."""
    uids = [row["article_uid"] for row in rows]
    urls = [row["source_url"] for row in rows]
    existing = session.execute(
        select(SageArticle.article_uid, SageArticle.source_url, SageArticle.content_hash)
        .where(
            (SageArticle.article_uid.in_(uids)) | (SageArticle.source_url.in_(urls))
        )
    ).all()
    by_uid = {record.article_uid: record for record in existing}
    by_url = {record.source_url: record for record in existing}
    to_insert: list[dict[str, Any]] = []
    to_update: list[dict[str, Any]] = []
    unchanged: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    for row in rows:
        current = by_uid.get(row["article_uid"])
        url_owner = by_url.get(row["source_url"])
        if url_owner and url_owner.article_uid != row["article_uid"]:
            conflict = {
                "article_uid": row["article_uid"],
                "reason": (
                    "source_url déjà associée à l'article_uid "
                    f"{url_owner.article_uid}"
                ),
            }
            conflicts.append(conflict)
            status = "rejected"
        elif current is None:
            to_insert.append(row)
            status = "inserted"
        elif current.content_hash == row["content_hash"]:
            unchanged.append(row)
            status = "unchanged"
        else:
            to_update.append(row)
            status = "updated"
        if verbose:
            LOGGER.info("article_uid=%s statut=%s", row["article_uid"], status)

    return to_insert, to_update, unchanged, conflicts


def upsert_batch(session: Any, rows: list[dict[str, Any]]) -> None:
    """Exécute un UPSERT qui refuse les mises à jour de hash identique."""
    if not rows:
        return
    statement = insert(SageArticle).values(rows)
    excluded = statement.excluded
    update_fields = {
        field: getattr(excluded, field)
        for field in (*CONTENT_FIELDS, "content_hash")
    }
    update_fields["updated_at"] = func.now()
    statement = statement.on_conflict_do_update(
        index_elements=[SageArticle.article_uid],
        set_=update_fields,
        where=SageArticle.content_hash.is_distinct_from(excluded.content_hash),
    )
    session.execute(statement)


def database_target() -> str:
    """Retourne une cible lisible sans identifiants ni mot de passe."""
    from sqlalchemy.engine import make_url

    url = make_url(DATABASE_URL)
    return f"{url.database}@{url.host}:{url.port or 5432}"


def write_report(report: dict[str, Any]) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    path = REPORTS_DIR / f"sage_articles_import_{timestamp}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-file", type=Path, default=RAG_DATASET_FILE)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    if args.batch_size <= 0:
        parser.error("--batch-size doit être strictement positif")
    return args


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    started = time.monotonic()
    source = args.input_file.expanduser().resolve()
    errors: list[str] = []
    rejections: list[dict[str, Any]] = []
    counters = ImportCounters()
    file_hash = ""

    try:
        if not source.is_file():
            raise FileNotFoundError(f"Dataset introuvable : {source}")
        file_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        dataframe = pd.read_csv(
            source, encoding="utf-8-sig", dtype=str, keep_default_na=False
        )
        missing_columns = sorted(REQUIRED_COLUMNS - set(dataframe.columns))
        if missing_columns:
            raise ValueError(
                "Colonnes obligatoires absentes : " + ", ".join(missing_columns)
            )

        counters.total = len(dataframe)
        LOGGER.info("Début de l'import%s", " (dry-run)" if args.dry_run else "")
        LOGGER.info("Fichier source : %s", source)
        LOGGER.info("Lignes : %s", counters.total)
        LOGGER.info("Colonnes : %s", ", ".join(dataframe.columns))
        LOGGER.info("Base cible : %s", database_target())
        LOGGER.info("Table cible : sage_articles")

        prepared, validation_rejections = prepare_rows(dataframe, args.verbose)
        rejections.extend(validation_rejections)
        with SessionLocal() as session:
            to_insert, to_update, unchanged, conflicts = classify_rows(
                session, prepared, args.verbose
            )
            rejections.extend(conflicts)
            counters.valid = len(prepared) - len(conflicts)
            counters.rejected = len(rejections)
            counters.inserted = len(to_insert)
            counters.updated = len(to_update)
            counters.unchanged = len(unchanged)

            if args.dry_run:
                session.rollback()
            else:
                pending = to_insert + to_update
                for batch_number, batch in enumerate(
                    batched(pending, args.batch_size), start=1
                ):
                    LOGGER.info(
                        "Traitement du batch %s (%s article(s))",
                        batch_number,
                        len(batch),
                    )
                    upsert_batch(session, batch)
                    session.commit()

        duration = time.monotonic() - started
        LOGGER.info(
            "Résultat : inserted=%s updated=%s unchanged=%s rejected=%s",
            counters.inserted,
            counters.updated,
            counters.unchanged,
            counters.rejected,
        )
        report = {
            "date": datetime.now(UTC).isoformat(),
            "dry_run": args.dry_run,
            "source_file": str(source),
            "source_sha256": file_hash,
            **asdict(counters),
            "duration_seconds": round(duration, 3),
            "errors": errors,
            "rejected_rows": rejections[:MAX_REJECTIONS_IN_REPORT],
        }
        report_path = write_report(report)
        LOGGER.info("Durée totale : %.3f s", duration)
        LOGGER.info("Rapport : %s", report_path)
        return 0
    except (
        OSError,
        UnicodeError,
        ValueError,
        pd.errors.ParserError,
        SQLAlchemyError,
    ) as error:
        errors.append(f"{type(error).__name__}: {error}")
        LOGGER.exception("Échec bloquant de l'import")
        report = {
            "date": datetime.now(UTC).isoformat(),
            "dry_run": args.dry_run,
            "source_file": str(source),
            "source_sha256": file_hash,
            **asdict(counters),
            "duration_seconds": round(time.monotonic() - started, 3),
            "errors": errors,
            "rejected_rows": rejections[:MAX_REJECTIONS_IN_REPORT],
        }
        report_path = write_report(report)
        LOGGER.error("Rapport d'échec : %s", report_path)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
