#!/usr/bin/env python3
"""Validation bloquante des chunks Sage destinés aux futurs embeddings."""

from __future__ import annotations

import csv
import json
import logging
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import CHUNKS_JSONL_FILE, RAG_DATASET_FILE  # noqa: E402

from services.knowledge_pipeline.chunking.chunk_sage_articles import (  # noqa: E402
    MAX_CHUNK_CHARS,
    MIN_CHUNK_CHARS,
)

DEFAULT_CHUNKS_FILE = CHUNKS_JSONL_FILE
DEFAULT_ARTICLES_FILE = RAG_DATASET_FILE

ALLOWED_SECTIONS = {
    "probleme",
    "cause_probable",
    "solution",
    "etapes_resolution",
    "contenu_general",
}
FORBIDDEN_ARTIFICIAL_TEXTS = {
    "cause non precisee dans l'article.",
    "non detaillees dans l'article.",
    "non precises.",
}
FORBIDDEN_NOISE_MARKERS = {
    "services et assistance",
    "espace client my sage",
    "sage university",
    "forums de la communaute",
    "informations legales",
    "protection de la vie privee",
    "plan du site",
    "est-ce que cela a aide",
}

LOGGER = logging.getLogger("validation_chunks")


class ChunkValidationError(RuntimeError):
    """Erreur empêchant l'utilisation des chunks."""


def _normalize(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.replace("’", "'").replace("‘", "'").lower()
    return re.sub(r"\s+", " ", text).strip()


def _load_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"ligne {line_number}: JSON invalide ({exc.msg})")
                continue
            if not isinstance(value, dict):
                errors.append(f"ligne {line_number}: le chunk JSON doit être un objet")
                continue
            value["_line_number"] = line_number
            records.append(value)
    return records, errors


def validate_chunks(
    chunks_path: Path = DEFAULT_CHUNKS_FILE,
    articles_path: Path = DEFAULT_ARTICLES_FILE,
) -> dict[str, float | int]:
    chunks_path = Path(chunks_path)
    articles_path = Path(articles_path)
    if not chunks_path.is_file():
        raise ChunkValidationError(f"Fichier chunks absent: {chunks_path}")
    if chunks_path.stat().st_size == 0:
        raise ChunkValidationError(f"Fichier chunks vide: {chunks_path}")
    if not articles_path.is_file():
        raise ChunkValidationError(f"Dataset source absent: {articles_path}")

    try:
        records, errors = _load_jsonl(chunks_path)
        with articles_path.open("r", encoding="utf-8-sig", newline="") as stream:
            source_ids = {
                row.get("id", "").strip()
                for row in csv.DictReader(stream)
                if row.get("id", "").strip()
            }
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ChunkValidationError(f"Lecture impossible: {type(exc).__name__}: {exc}") from exc

    if not records:
        errors.append("aucun chunk JSON exploitable")

    warnings: list[str] = []
    chunk_ids: set[str] = set()
    chunks_by_article: dict[str, list[dict[str, Any]]] = defaultdict(list)
    duplicate_texts = 0
    sizes: list[int] = []
    section_counts: Counter[str] = Counter()

    for record in records:
        line_number = record.pop("_line_number", "?")
        chunk_id = str(record.get("chunk_id") or "").strip()
        article_id = str(record.get("article_id") or "").strip()
        text = str(record.get("text") or "").strip()
        metadata = record.get("metadata")

        if not chunk_id:
            errors.append(f"ligne {line_number}: chunk_id vide")
        elif chunk_id in chunk_ids:
            errors.append(f"ligne {line_number}: chunk_id dupliqué ({chunk_id})")
        else:
            chunk_ids.add(chunk_id)
        if not article_id:
            errors.append(f"ligne {line_number}: article_id vide")
        if not text:
            errors.append(f"ligne {line_number}: text vide")
        if not isinstance(metadata, dict):
            errors.append(f"ligne {line_number}: metadata absente ou invalide")
            continue

        source_url = str(metadata.get("source_url") or "").strip()
        produit = str(metadata.get("produit") or "").strip()
        section = str(metadata.get("section") or "").strip()
        chunk_index = metadata.get("chunk_index")
        total_chunks = metadata.get("total_chunks")

        if not source_url:
            errors.append(f"ligne {line_number}: source_url vide")
        if not produit:
            errors.append(f"ligne {line_number}: produit vide sans fallback")
        if section not in ALLOWED_SECTIONS:
            errors.append(f"ligne {line_number}: section inconnue ({section})")
        else:
            section_counts[section] += 1
        if not isinstance(chunk_index, int) or chunk_index < 1:
            errors.append(f"ligne {line_number}: chunk_index invalide")
        if not isinstance(total_chunks, int) or total_chunks < 1:
            errors.append(f"ligne {line_number}: total_chunks invalide")

        normalized_text = _normalize(text)
        if any(value in normalized_text for value in FORBIDDEN_ARTIFICIAL_TEXTS):
            errors.append(f"ligne {line_number}: texte artificiel interdit")
        if any(value in normalized_text for value in FORBIDDEN_NOISE_MARKERS):
            errors.append(f"ligne {line_number}: navigation ou footer détecté")

        size = len(text)
        sizes.append(size)
        if size > MAX_CHUNK_CHARS:
            errors.append(
                f"ligne {line_number}: chunk trop long ({size} > {MAX_CHUNK_CHARS})"
            )
        elif size < MIN_CHUNK_CHARS:
            warnings.append(f"ligne {line_number}: chunk court ({size} caractères)")

        if article_id:
            chunks_by_article[article_id].append(record)

    for article_id, article_chunks in chunks_by_article.items():
        texts = [_normalize(record.get("text", "")) for record in article_chunks]
        duplicates = len(texts) - len(set(texts))
        duplicate_texts += duplicates
        if duplicates:
            errors.append(f"article {article_id}: {duplicates} chunk(s) strictement dupliqué(s)")

        raw_indexes = [record.get("metadata", {}).get("chunk_index") for record in article_chunks]
        indexes = sorted(index for index in raw_indexes if isinstance(index, int))
        declared_totals = {
            record.get("metadata", {}).get("total_chunks") for record in article_chunks
        }
        expected_indexes = list(range(1, len(article_chunks) + 1))
        if indexes != expected_indexes:
            errors.append(f"article {article_id}: séquence chunk_index incohérente")
        if declared_totals != {len(article_chunks)}:
            errors.append(f"article {article_id}: total_chunks incohérent")

    missing_articles = source_ids - set(chunks_by_article)
    unknown_articles = set(chunks_by_article) - source_ids
    if missing_articles:
        errors.append(f"{len(missing_articles)} article(s) source sans chunk")
    if unknown_articles:
        errors.append(f"{len(unknown_articles)} article_id inconnu(s)")

    metrics: dict[str, float | int] = {
        "source_articles": len(source_ids),
        "total_chunks": len(records),
        "chunks_per_article": len(records) / len(source_ids) if source_ids else 0.0,
        "average_chars": sum(sizes) / len(sizes) if sizes else 0.0,
        "min_chars": min(sizes) if sizes else 0,
        "max_chars": max(sizes) if sizes else 0,
        "missing_articles": len(missing_articles),
        "duplicates": duplicate_texts,
        "blocking_errors": len(errors),
        "warnings": len(warnings),
    }

    LOGGER.info("Articles sources: %d", metrics["source_articles"])
    LOGGER.info("Chunks: %d", metrics["total_chunks"])
    LOGGER.info("Moyenne chunks/article: %.2f", metrics["chunks_per_article"])
    LOGGER.info("Taille moyenne: %.1f", metrics["average_chars"])
    LOGGER.info("Taille min/max: %d/%d", metrics["min_chars"], metrics["max_chars"])
    LOGGER.info("Répartition par section: %s", dict(sorted(section_counts.items())))
    LOGGER.info("Articles sans chunk: %d", metrics["missing_articles"])
    LOGGER.info("Doublons: %d", metrics["duplicates"])
    LOGGER.info("Erreurs bloquantes: %d", metrics["blocking_errors"])
    LOGGER.info("Avertissements: %d", metrics["warnings"])
    for warning in warnings[:10]:
        LOGGER.warning(warning)

    if errors:
        preview = "\n- ".join(errors[:20])
        suffix = "\n- ..." if len(errors) > 20 else ""
        raise ChunkValidationError(
            f"Validation des chunks échouée ({len(errors)} erreur(s)):\n- {preview}{suffix}"
        )
    LOGGER.info("VALIDATION OK - Les chunks sont exploitables")
    return metrics


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    try:
        validate_chunks()
    except ChunkValidationError as exc:
        LOGGER.error("VALIDATION ÉCHOUÉE - %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
