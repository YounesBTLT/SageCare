#!/usr/bin/env python3
"""Recherche sémantique locale dans l'index Chroma Sage."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import CHROMA_DIR, INDEX_MANIFEST_FILE  # noqa: E402

from services.knowledge_pipeline.embeddings.build_vector_index import (  # noqa: E402
    EMBEDDING_MODEL,
    VectorIndexError,
    encode_texts,
    load_embedding_model,
)

CHROMA_PATH = CHROMA_DIR
MANIFEST_PATH = INDEX_MANIFEST_FILE

LOGGER = logging.getLogger("search_vector_index")


def load_manifest(path: Path = MANIFEST_PATH) -> dict[str, Any]:
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise VectorIndexError(f"manifeste absent ou invalide: {exc}") from exc
    required = {"collection_name", "embedding_model", "embedding_dimension", "chroma_path"}
    missing = sorted(required - manifest.keys())
    if missing:
        raise VectorIndexError(f"clés absentes du manifeste: {', '.join(missing)}")
    return manifest


def build_where(produit: str | None, section: str | None) -> dict[str, Any] | None:
    filters = []
    if produit:
        filters.append({"produit": produit})
    if section:
        filters.append({"section": section})
    if not filters:
        return None
    return filters[0] if len(filters) == 1 else {"$and": filters}


def open_collection(chroma_path: Path, collection_name: str, client_factory: Any | None = None):
    if client_factory is None:
        try:
            import chromadb
            client_factory = chromadb.PersistentClient
        except Exception as exc:
            raise VectorIndexError(f"ChromaDB indisponible: {exc}") from exc
    client = client_factory(path=str(chroma_path))
    try:
        collection = client.get_collection(name=collection_name)
    except Exception as exc:
        raise VectorIndexError(f"collection Chroma inaccessible: {exc}") from exc
    return client, collection


def search_index(
    query: str,
    top_k: int = 5,
    produit: str | None = None,
    section: str | None = None,
    manifest_path: Path = MANIFEST_PATH,
    chroma_path: Path = CHROMA_PATH,
    model: Any | None = None,
    client_factory: Any | None = None,
    expected_model: str | None = None,
) -> list[dict[str, Any]]:
    query = str(query).strip()
    if not query:
        raise VectorIndexError("la requête ne peut pas être vide")
    if top_k < 1:
        raise VectorIndexError("top-k doit être supérieur ou égal à 1")
    manifest = load_manifest(manifest_path)
    configured_model = expected_model or os.getenv("SAGE_EMBEDDING_MODEL", EMBEDDING_MODEL)
    if manifest["embedding_model"] != configured_model:
        raise VectorIndexError(
            "le modèle configuré ne correspond pas au manifeste: "
            f"{configured_model!r} != {manifest['embedding_model']!r}"
        )
    model = model or load_embedding_model(manifest["embedding_model"])
    vector = encode_texts(model, [query], 1)[0]
    if len(vector) != int(manifest["embedding_dimension"]):
        raise VectorIndexError("la dimension de la requête ne correspond pas à l'index")
    _, collection = open_collection(
        chroma_path, manifest["collection_name"], client_factory
    )
    arguments: dict[str, Any] = {
        "query_embeddings": [vector],
        "n_results": min(top_k, int(manifest.get("chunk_count", top_k))),
        "include": ["documents", "metadatas", "distances"],
    }
    where = build_where(produit, section)
    if where:
        arguments["where"] = where
    raw = collection.query(**arguments)
    ids = (raw.get("ids") or [[]])[0]
    documents = (raw.get("documents") or [[]])[0]
    metadatas = (raw.get("metadatas") or [[]])[0]
    distances = (raw.get("distances") or [[]])[0]
    return [
        {"chunk_id": chunk_id, "text": document, "metadata": metadata, "distance": distance}
        for chunk_id, document, metadata, distance in zip(ids, documents, metadatas, distances)
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recherche dans l'index Sage local.")
    parser.add_argument("query", help="Question à rechercher")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--produit")
    parser.add_argument("--section")
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    args = parse_args()
    started_at = time.perf_counter()
    try:
        results = search_index(args.query, args.top_k, args.produit, args.section)
    except VectorIndexError as exc:
        LOGGER.error("RECHERCHE ÉCHOUÉE - %s", exc)
        return 1
    print(f"Requête : {args.query}")
    print(f"Top-k : {args.top_k}")
    print(f"Filtres : produit={args.produit or '-'}, section={args.section or '-'}")
    print(f"Temps de recherche : {time.perf_counter() - started_at:.3f} s")
    for rank, result in enumerate(results, start=1):
        metadata = result["metadata"] or {}
        print(f"\n[{rank}] distance={float(result['distance']):.6f}")
        print(f"Problème : {metadata.get('probleme', '')}")
        print(f"Produit : {metadata.get('produit', '')}")
        print(f"Section : {metadata.get('section', '')}")
        print(f"Texte : {result['text']}")
        print(f"URL : {metadata.get('source_url', '')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
