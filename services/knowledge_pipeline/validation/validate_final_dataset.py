#!/usr/bin/env python3
"""Validation bloquante du dataset RAG final."""

from __future__ import annotations

import csv
import logging
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import RAG_DATASET_FILE, RAW_ARTICLES_FILE  # noqa: E402

DEFAULT_FINAL_DATASET = RAG_DATASET_FILE
DEFAULT_RAW_DATASET = RAW_ARTICLES_FILE
MIN_FINAL_COVERAGE = 0.80

EXPECTED_COLUMNS = [
    "id",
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
]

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

LOGGER = logging.getLogger("validation_finale")


class FinalDatasetValidationError(RuntimeError):
    """Erreur empêchant l'utilisation ou l'archivage du dataset final."""


def normalize_text(value: object) -> str:
    """Normalise un texte pour les contrôles, sans modifier le dataset."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(character for character in text if not unicodedata.combining(character))
    text = text.replace("’", "'").replace("‘", "'").lower()
    return re.sub(r"\s+", " ", text).strip()


def normalize_url_for_comparison(url: str) -> str:
    compact_url = re.sub(r"\s+", "", str(url or ""))
    if not compact_url:
        return ""
    parts = urlsplit(compact_url)
    solution_ids = parse_qs(parts.query, keep_blank_values=True).get("solutionid", [])
    if solution_ids and solution_ids[0]:
        return f"{parts.netloc.lower()}|solutionid={solution_ids[0]}"
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, "")
    )


def validate_final_dataset(path: Path) -> dict[str, int]:
    """Valide le fichier RAG final et retourne ses métriques."""
    path = Path(path)
    LOGGER.info("Début de la validation du dataset final: %s", path)

    if not path.is_file():
        raise FinalDatasetValidationError(f"Dataset final absent: {path}")
    if path.stat().st_size == 0:
        raise FinalDatasetValidationError(f"Dataset final vide: {path}")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fieldnames = list(reader.fieldnames or [])
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise FinalDatasetValidationError(
            f"Impossible de lire le dataset final: {type(exc).__name__}: {exc}"
        ) from exc

    if fieldnames != EXPECTED_COLUMNS:
        raise FinalDatasetValidationError(
            "Schéma invalide. Colonnes attendues, dans l'ordre: "
            + ", ".join(EXPECTED_COLUMNS)
            + ". Colonnes reçues: "
            + ", ".join(fieldnames)
        )
    if not rows:
        raise FinalDatasetValidationError("Dataset final sans ligne de données")

    seen_ids: set[str] = set()
    errors: list[str] = []
    artificial_text_count = 0

    for row_number, row in enumerate(rows, start=2):
        article_id = str(row.get("id") or "").strip()
        if not article_id:
            errors.append(f"ligne {row_number}: id vide")
        elif article_id in seen_ids:
            errors.append(f"ligne {row_number}: id dupliqué ({article_id})")
        else:
            seen_ids.add(article_id)

        if not str(row.get("source_url") or "").strip():
            errors.append(f"ligne {row_number}: source_url vide")
        if not str(row.get("probleme") or "").strip():
            errors.append(f"ligne {row_number}: probleme vide")
        if not str(row.get("solution") or "").strip() and not str(
            row.get("etapes_resolution") or ""
        ).strip():
            errors.append(f"ligne {row_number}: solution et étapes vides")
        if not str(row.get("texte_rag") or "").strip():
            errors.append(f"ligne {row_number}: texte_rag vide")

        solution_key = normalize_text(row.get("solution", ""))
        steps_key = normalize_text(row.get("etapes_resolution", ""))
        if solution_key and solution_key == steps_key:
            errors.append(f"ligne {row_number}: solution identique aux étapes")

        for column, value in row.items():
            normalized_value = normalize_text(value)
            for forbidden_text in FORBIDDEN_ARTIFICIAL_TEXTS:
                if forbidden_text in normalized_value:
                    artificial_text_count += 1
                    errors.append(
                        f"ligne {row_number}: texte artificiel interdit dans {column}"
                    )
                    break
            if any(marker in normalized_value for marker in FORBIDDEN_NOISE_MARKERS):
                errors.append(f"ligne {row_number}: bruit de navigation dans {column}")

    coverage_rate = 1.0
    if path.resolve() == DEFAULT_FINAL_DATASET.resolve() and DEFAULT_RAW_DATASET.is_file():
        try:
            with DEFAULT_RAW_DATASET.open("r", encoding="utf-8-sig", newline="") as stream:
                raw_urls = {
                    normalize_url_for_comparison(row.get("url", ""))
                    for row in csv.DictReader(stream)
                    if row.get("url", "").strip()
                }
        except (OSError, UnicodeError, csv.Error) as exc:
            raise FinalDatasetValidationError(
                f"Impossible de calculer la couverture du brut: {type(exc).__name__}: {exc}"
            ) from exc
        final_urls = {
            normalize_url_for_comparison(row.get("source_url", ""))
            for row in rows
            if row.get("source_url", "").strip()
        }
        coverage_rate = len(final_urls & raw_urls) / len(raw_urls) if raw_urls else 0.0
        if coverage_rate < MIN_FINAL_COVERAGE:
            errors.append(
                f"couverture finale {coverage_rate:.1%} inférieure au minimum "
                f"{MIN_FINAL_COVERAGE:.0%}"
            )

    if errors:
        preview = "\n- ".join(errors[:20])
        suffix = "\n- ..." if len(errors) > 20 else ""
        raise FinalDatasetValidationError(
            f"Dataset final invalide ({len(errors)} erreur(s)):\n- {preview}{suffix}"
        )

    metrics = {
        "total_rows": len(rows),
        "unique_ids": len(seen_ids),
        "artificial_texts": artificial_text_count,
        "coverage_percent": round(coverage_rate * 100),
    }
    LOGGER.info("- Lignes valides: %d", metrics["total_rows"])
    LOGGER.info("- Identifiants uniques: %d", metrics["unique_ids"])
    LOGGER.info("- Textes artificiels interdits: %d", metrics["artificial_texts"])
    LOGGER.info("- Couverture du dataset brut: %.1f%%", coverage_rate * 100)
    LOGGER.info("VALIDATION OK - Le dataset final est exploitable")
    return metrics


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    try:
        validate_final_dataset(DEFAULT_FINAL_DATASET)
    except FinalDatasetValidationError as exc:
        LOGGER.error("VALIDATION ÉCHOUÉE - %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
