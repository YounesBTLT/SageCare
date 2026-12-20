#!/usr/bin/env python3
"""Validation bloquante du dataset brut Sage avant son prétraitement."""

from __future__ import annotations

import csv
import logging
import sys
from collections import Counter
from pathlib import Path


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import RAW_ARTICLES_FILE  # noqa: E402

DEFAULT_RAW_DATASET = RAW_ARTICLES_FILE

from services.knowledge_pipeline.preprocessing.preprocess_sage_kb import (  # noqa: E402
    process_row,
    validate_and_prepare_rows,
)

MIN_URL_RATE = 1.0
MIN_PROBLEM_RATE = 0.90
MIN_SOLUTION_RATE = 0.80

REQUIRED_COLUMNS = {
    "titre_liste",
    "titre_article",
    "url",
    "cause",
    "resolution",
    "contenu_complet",
}

LOGGER = logging.getLogger("validation_raw")


class RawDatasetValidationError(RuntimeError):
    """Erreur empêchant le lancement du preprocessing."""


def _read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    """Lit le CSV UTF-8 produit par le scraper."""
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fieldnames = list(reader.fieldnames or [])
            rows = [
                {str(key): str(value or "") for key, value in row.items() if key is not None}
                for row in reader
            ]
    except (OSError, UnicodeError, csv.Error) as exc:
        raise RawDatasetValidationError(
            f"Impossible de lire le fichier CSV {path}: {type(exc).__name__}: {exc}"
        ) from exc

    return rows, fieldnames


def validate_raw_dataset(path: Path) -> dict[str, int]:
    """Valide le CSV brut et retourne ses principales métriques."""
    path = Path(path)
    LOGGER.info("Début de la validation du dataset brut: %s", path)

    if not path.is_file():
        raise RawDatasetValidationError(f"Fichier brut absent: {path}")
    if path.stat().st_size == 0:
        raise RawDatasetValidationError(f"Fichier brut vide: {path}")

    rows, fieldnames = _read_csv(path)
    missing_columns = REQUIRED_COLUMNS - set(fieldnames)
    if missing_columns:
        raise RawDatasetValidationError(
            "Colonnes obligatoires absentes: " + ", ".join(sorted(missing_columns))
        )
    if not rows:
        raise RawDatasetValidationError(
            f"Fichier brut sans ligne de données exploitable: {path}"
        )

    urls = [row.get("url", "").strip() for row in rows]
    usable_urls = [url for url in urls if url]
    if not usable_urls:
        raise RawDatasetValidationError("Aucune URL exploitable dans la colonne url")

    usable_content = sum(bool(row.get("contenu_complet", "").strip()) for row in rows)
    if usable_content == 0:
        raise RawDatasetValidationError("Aucun contenu_complet exploitable")

    prepared_rows, _ = validate_and_prepare_rows(rows, fieldnames)
    processed_articles = [
        process_row(row, original_index=index + 2)
        for index, row in enumerate(prepared_rows)
    ]

    url_counts = Counter(usable_urls)
    duplicate_urls = sum(count - 1 for count in url_counts.values() if count > 1)
    failed_rows = sum(
        1
        for row in rows
        if row.get("statut_scraping", "").strip().lower() == "echec"
    )
    missing_resolution = sum(1 for row in rows if not row.get("resolution", "").strip())
    missing_cause = sum(1 for row in rows if not row.get("cause", "").strip())
    incomplete_rows = sum(
        1
        for row in rows
        if row.get("statut_scraping", "").strip().lower() == "incomplet"
    )
    direct_resolutions = sum(bool(row.get("resolution", "").strip()) for row in rows)
    exploitable_problems = sum(bool(article.probleme.strip()) for article in processed_articles)
    exploitable_solutions = sum(
        bool(article.solution.strip() or article.etapes_resolution.strip())
        for article in processed_articles
    )
    recovered_resolutions = sum(
        not rows[index].get("resolution", "").strip()
        and bool(article.solution.strip() or article.etapes_resolution.strip())
        for index, article in enumerate(processed_articles)
    )
    truly_missing_solutions = len(rows) - exploitable_solutions

    url_rate = len(usable_urls) / len(rows)
    problem_rate = exploitable_problems / len(rows)
    solution_rate = exploitable_solutions / len(rows)
    quality_errors = []
    if url_rate < MIN_URL_RATE:
        quality_errors.append(
            f"taux d'URL {url_rate:.1%} inférieur au minimum {MIN_URL_RATE:.0%}"
        )
    if problem_rate < MIN_PROBLEM_RATE:
        quality_errors.append(
            f"taux de problèmes {problem_rate:.1%} inférieur au minimum {MIN_PROBLEM_RATE:.0%}"
        )
    if solution_rate < MIN_SOLUTION_RATE:
        quality_errors.append(
            f"taux de solutions {solution_rate:.1%} inférieur au minimum {MIN_SOLUTION_RATE:.0%}"
        )
    if quality_errors:
        raise RawDatasetValidationError("Qualité insuffisante: " + "; ".join(quality_errors))

    metrics = {
        "total_rows": len(rows),
        "usable_urls": len(usable_urls),
        "duplicate_urls": duplicate_urls,
        "failed_rows": failed_rows,
        "missing_resolution": missing_resolution,
        "missing_cause": missing_cause,
        "usable_content": usable_content,
        "direct_resolutions": direct_resolutions,
        "recovered_resolutions": recovered_resolutions,
        "truly_missing_solutions": truly_missing_solutions,
        "exploitable_problems": exploitable_problems,
        "exploitable_solutions": exploitable_solutions,
        "incomplete_rows": incomplete_rows,
    }

    LOGGER.info("Rapport de validation du dataset brut")
    LOGGER.info("- Lignes totales: %d", metrics["total_rows"])
    LOGGER.info("- URL exploitables: %d", metrics["usable_urls"])
    LOGGER.info("- URL dupliquées: %d", metrics["duplicate_urls"])
    LOGGER.info("- Articles en échec: %d", metrics["failed_rows"])
    LOGGER.info("- Articles sans résolution: %d", metrics["missing_resolution"])
    LOGGER.info("- Articles sans cause: %d", metrics["missing_cause"])
    LOGGER.info("- Contenus exploitables: %d (%.1f%%)", usable_content, usable_content / len(rows) * 100)
    LOGGER.info("- Résolutions directement présentes: %d", direct_resolutions)
    LOGGER.info("- Résolutions récupérées depuis le corps: %d", recovered_resolutions)
    LOGGER.info("- Articles réellement sans solution: %d", truly_missing_solutions)
    LOGGER.info("- Problèmes exploitables: %d (%.1f%%)", exploitable_problems, problem_rate * 100)
    LOGGER.info("- Solutions exploitables: %d (%.1f%%)", exploitable_solutions, solution_rate * 100)

    if duplicate_urls:
        LOGGER.warning("URL dupliquées détectées: %d", duplicate_urls)
    if failed_rows:
        LOGGER.warning("Articles avec statut_scraping=echec: %d", failed_rows)
    if missing_resolution:
        LOGGER.warning("Articles sans résolution: %d", missing_resolution)
    if missing_cause:
        LOGGER.warning("Articles sans cause: %d (non bloquant)", missing_cause)
    if recovered_resolutions:
        LOGGER.warning(
            "Résolutions absentes de la colonne mais récupérables dans contenu_complet: %d",
            recovered_resolutions,
        )
    if incomplete_rows:
        LOGGER.warning("Articles marqués incomplet: %d", incomplete_rows)

    LOGGER.info("VALIDATION OK - Le dataset brut est exploitable")
    return metrics


def main() -> int:
    """Point d'entrée CLI compatible avec une tâche Airflow/BashOperator."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    try:
        validate_raw_dataset(DEFAULT_RAW_DATASET)
    except RawDatasetValidationError as exc:
        LOGGER.error("VALIDATION ÉCHOUÉE - %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
