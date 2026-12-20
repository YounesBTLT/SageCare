"""Source unique de vérité pour les chemins du pipeline Sage."""

from __future__ import annotations

import os
from pathlib import Path


_DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(
    os.getenv("SAGE_PROJECT_ROOT", str(_DEFAULT_PROJECT_ROOT))
).expanduser().resolve()

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
ARCHIVES_DIR = DATA_DIR / "archives"

RAW_ARTICLES_FILE = RAW_DATA_DIR / "sage_articles_extraits.csv"
RAG_DATASET_FILE = PROCESSED_DATA_DIR / "sage_articles_rag.csv"
REJECTED_DATASET_FILE = PROCESSED_DATA_DIR / "sage_articles_rejected.csv"
CHUNKS_JSONL_FILE = PROCESSED_DATA_DIR / "sage_articles_chunks.jsonl"
CHUNKS_CSV_FILE = PROCESSED_DATA_DIR / "sage_articles_chunks.csv"
CHROMA_DIR = VECTOR_STORE_DIR / "chroma"
INDEX_MANIFEST_FILE = VECTOR_STORE_DIR / "index_manifest.json"


def ensure_data_directories() -> None:
    """Crée uniquement les quatre répertoires canoniques du pipeline."""
    for directory in (RAW_DATA_DIR, PROCESSED_DATA_DIR, VECTOR_STORE_DIR, ARCHIVES_DIR):
        directory.mkdir(parents=True, exist_ok=True)
