#!/usr/bin/env python3
"""Orchestration locale du pipeline Sage KnowledgeBase."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import (  # noqa: E402
    ARCHIVES_DIR, CHROMA_DIR, CHUNKS_CSV_FILE, CHUNKS_JSONL_FILE,
    INDEX_MANIFEST_FILE, PROJECT_ROOT, RAG_DATASET_FILE, ensure_data_directories,
)

FINAL_DATASET = RAG_DATASET_FILE
CHUNKS_JSONL = CHUNKS_JSONL_FILE
CHUNKS_CSV = CHUNKS_CSV_FILE
INDEX_MANIFEST = INDEX_MANIFEST_FILE
ARCHIVE_VECTOR_STORE = os.getenv("SAGE_ARCHIVE_VECTOR_STORE", "false").lower() in {
    "1", "true", "yes", "on"
}


def run_script_step(
    name: str,
    relative_script: Path,
    environment: dict[str, str] | None = None,
) -> float:
    """Exécute une étape Python et laisse ses logs visibles dans la console."""
    script_path = PROJECT_ROOT / relative_script
    started_at = time.perf_counter()
    print(f"\n>>> DÉBUT - {name}", flush=True)
    print(f"Commande: {sys.executable} {script_path}", flush=True)
    process_environment = os.environ.copy()
    if environment:
        process_environment.update(environment)
    process_environment["SAGE_PROJECT_ROOT"] = str(PROJECT_ROOT)
    process_environment["PYTHONPATH"] = str(PROJECT_ROOT)
    try:
        subprocess.run(
            [sys.executable, str(script_path)],
            cwd=PROJECT_ROOT,
            env=process_environment,
            check=True,
        )
    finally:
        duration = time.perf_counter() - started_at
        print(f"<<< FIN - {name} ({duration:.2f} s)", flush=True)
    return duration


def archive_final_dataset() -> list[Path]:
    """Copie le dataset final validé dans les archives sans supprimer l'original."""
    ARCHIVES_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    archive_paths: list[Path] = []
    for source in (FINAL_DATASET, CHUNKS_JSONL, CHUNKS_CSV, INDEX_MANIFEST):
        if source in (CHUNKS_CSV, INDEX_MANIFEST) and not source.is_file():
            continue
        archive_path = ARCHIVES_DIR / f"{source.stem}_{timestamp}{source.suffix}"
        shutil.copy2(source, archive_path)
        archive_paths.append(archive_path)
    if ARCHIVE_VECTOR_STORE and CHROMA_DIR.is_dir():
        archive_path = ARCHIVES_DIR / f"chroma_{timestamp}"
        shutil.copytree(CHROMA_DIR, archive_path)
        archive_paths.append(archive_path)
    return archive_paths


def run_callable_step(
    name: str, action: Callable[[], list[Path]]
) -> tuple[float, list[Path]]:
    """Exécute une étape locale non Python et mesure sa durée."""
    started_at = time.perf_counter()
    print(f"\n>>> DÉBUT - {name}", flush=True)
    try:
        result = action()
    finally:
        duration = time.perf_counter() - started_at
        print(f"<<< FIN - {name} ({duration:.2f} s)", flush=True)
    return duration, result


def print_summary(
    results: list[tuple[str, str, float | None]],
    archive_paths: list[Path] | None = None,
) -> None:
    """Affiche le bilan des étapes exécutées ou ignorées."""
    print("\n=== RÉSUMÉ DU PIPELINE ===", flush=True)
    for name, status, duration in results:
        duration_text = "-" if duration is None else f"{duration:.2f} s"
        print(f"- {name}: {status} ({duration_text})", flush=True)
    for archive_path in archive_paths or []:
        print(f"- Archive créée: {archive_path}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lance le pipeline Sage local complet.")
    parser.add_argument(
        "--skip-scraping",
        action="store_true",
        help="Réutilise le CSV brut existant sans accéder au site Sage.",
    )
    parser.add_argument(
        "--skip-indexing",
        action="store_true",
        help="N'effectue ni la reconstruction ni la validation de l'index vectoriel.",
    )
    return parser.parse_args()


def main() -> int:
    ensure_data_directories()
    args = parse_args()
    pipeline_started_at = time.perf_counter()
    results: list[tuple[str, str, float | None]] = []
    archive_paths: list[Path] | None = None

    steps = [
        (
            "Scraping Sage KnowledgeBase",
            Path("services") / "knowledge_pipeline" / "scraping" / "scrape_sage_kb.py",
            os.environ.copy(),
        ),
        (
            "Validation du dataset brut",
            Path("services") / "knowledge_pipeline" / "validation" / "validate_raw_data.py",
            None,
        ),
        (
            "Prétraitement RAG",
            Path("services") / "knowledge_pipeline" / "preprocessing" / "preprocess_sage_kb.py",
            None,
        ),
        (
            "Validation du dataset final",
            Path("services") / "knowledge_pipeline" / "validation" / "validate_final_dataset.py",
            None,
        ),
        (
            "Génération des chunks",
            Path("services") / "knowledge_pipeline" / "chunking" / "chunk_sage_articles.py",
            None,
        ),
        (
            "Validation des chunks",
            Path("services") / "knowledge_pipeline" / "validation" / "validate_chunks.py",
            None,
        ),
        (
            "Génération des embeddings et de l'index Chroma",
            Path("services") / "knowledge_pipeline" / "embeddings" / "build_vector_index.py",
            None,
        ),
        (
            "Validation de l'index vectoriel",
            Path("services") / "knowledge_pipeline" / "validation" / "validate_vector_index.py",
            None,
        ),
    ]

    try:
        for name, script, environment in steps:
            if args.skip_scraping and script == Path("services") / "knowledge_pipeline" / "scraping" / "scrape_sage_kb.py":
                print(f"\n>>> ÉTAPE IGNORÉE - {name}", flush=True)
                results.append((name, "IGNORÉE", None))
                continue
            if args.skip_indexing and script in {
                Path("services") / "knowledge_pipeline" / "embeddings" / "build_vector_index.py",
                Path("services") / "knowledge_pipeline" / "validation" / "validate_vector_index.py",
            }:
                print(f"\n>>> ÉTAPE IGNORÉE - {name}", flush=True)
                results.append((name, "IGNORÉE", None))
                continue

            step_started_at = time.perf_counter()
            try:
                duration = run_script_step(name, script, environment)
            except (subprocess.CalledProcessError, OSError):
                results.append((name, "ÉCHEC", time.perf_counter() - step_started_at))
                raise
            results.append((name, "SUCCÈS", duration))

        archive_started_at = time.perf_counter()
        try:
            archive_duration, archive_paths = run_callable_step(
                "Archivage du dataset final",
                archive_final_dataset,
            )
        except OSError:
            results.append(
                (
                    "Archivage du dataset final",
                    "ÉCHEC",
                    time.perf_counter() - archive_started_at,
                )
            )
            raise
        results.append(("Archivage du dataset final", "SUCCÈS", archive_duration))
    except subprocess.CalledProcessError as exc:
        print(
            f"\nPIPELINE ÉCHOUÉ - L'étape a retourné le code {exc.returncode}.",
            file=sys.stderr,
            flush=True,
        )
        print_summary(results)
        return exc.returncode if exc.returncode != 0 else 1
    except OSError as exc:
        print(f"\nPIPELINE ÉCHOUÉ - {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        print_summary(results)
        return 1

    total_duration = time.perf_counter() - pipeline_started_at
    print_summary(results, archive_paths)
    print(f"Pipeline terminé avec succès en {total_duration:.2f} s.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
