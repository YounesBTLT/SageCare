#!/usr/bin/env python3
"""Construit atomiquement un index Chroma à partir des chunks Sage."""

from __future__ import annotations

import gc
import hashlib
import json
import logging
import os
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import (  # noqa: E402
    CHROMA_DIR, CHUNKS_JSONL_FILE, INDEX_MANIFEST_FILE, PROJECT_ROOT, VECTOR_STORE_DIR,
)

CHUNKS_FILE = CHUNKS_JSONL_FILE
CHROMA_PATH = CHROMA_DIR
CHROMA_TMP_PATH = VECTOR_STORE_DIR / "chroma_tmp"
MANIFEST_PATH = INDEX_MANIFEST_FILE

DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_MODEL = os.getenv("SAGE_EMBEDDING_MODEL", DEFAULT_MODEL)
EMBEDDING_BATCH_SIZE = int(os.getenv("SAGE_EMBEDDING_BATCH_SIZE", "32"))
CHROMA_COLLECTION = os.getenv("SAGE_CHROMA_COLLECTION", "sage_kb_chunks")
ARCHIVE_VECTOR_STORE = os.getenv("SAGE_ARCHIVE_VECTOR_STORE", "false").lower() in {
    "1", "true", "yes", "on"
}

REQUIRED_METADATA = {
    "probleme", "produit", "section", "chunk_index", "total_chunks",
    "type_document", "mots_cles", "source_url", "question_possible",
}
LOGGER = logging.getLogger("build_vector_index")


class VectorIndexError(RuntimeError):
    """Erreur bloquante de construction de l'index."""


def validate_vector_store_permissions(directory: Path) -> None:
    """Teste réellement création, renommage et suppression avant les embeddings."""
    root = Path(directory)
    try:
        root.mkdir(parents=True, exist_ok=True)
        probe = Path(tempfile.mkdtemp(prefix=".permission_test_", dir=root))
        probe_file = probe / "write_test"
        renamed = probe.with_name(probe.name + "_renamed")
        probe_file.write_text("permission-check", encoding="utf-8")
        probe.rename(renamed)
        probe = renamed
    except OSError as exc:
        raise VectorIndexError(
            "Le répertoire vector_store n'autorise pas la création et le "
            f"renommage par l'utilisateur du pipeline: {root} "
            f"({type(exc).__name__}: {exc})"
        ) from exc
    finally:
        for candidate in (locals().get("renamed"), locals().get("probe")):
            if candidate and Path(candidate).exists():
                shutil.rmtree(candidate, ignore_errors=True)


def validate_chunk_record(record: dict[str, Any]) -> None:
    if not isinstance(record, dict):
        raise VectorIndexError("le chunk doit être un objet JSON")
    chunk_id = record.get("chunk_id")
    article_id = record.get("article_id")
    text = record.get("text")
    metadata = record.get("metadata")
    if not isinstance(chunk_id, str) or not chunk_id.strip():
        raise VectorIndexError("chunk_id absent ou invalide")
    if not isinstance(article_id, str) or not article_id.strip():
        raise VectorIndexError(f"article_id absent pour {chunk_id!r}")
    if not isinstance(text, str) or not text.strip():
        raise VectorIndexError(f"texte vide pour {chunk_id!r}")
    if not isinstance(metadata, dict):
        raise VectorIndexError(f"metadata absente pour {chunk_id!r}")
    missing = sorted(key for key in REQUIRED_METADATA if key not in metadata)
    if missing:
        raise VectorIndexError(f"metadata manquante pour {chunk_id!r}: {', '.join(missing)}")
    if not str(metadata.get("source_url") or "").strip():
        raise VectorIndexError(f"source_url vide pour {chunk_id!r}")
    if not str(metadata.get("produit") or "").strip():
        raise VectorIndexError(f"produit vide pour {chunk_id!r}")


def load_chunks(path: Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.is_file() or path.stat().st_size == 0:
        raise VectorIndexError(f"fichier de chunks absent ou vide: {path}")
    records: list[dict[str, Any]] = []
    ids: set[str] = set()
    try:
        with path.open("r", encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise VectorIndexError(
                        f"JSON invalide ligne {line_number}: {exc.msg}"
                    ) from exc
                try:
                    validate_chunk_record(record)
                except VectorIndexError as exc:
                    raise VectorIndexError(f"ligne {line_number}: {exc}") from exc
                chunk_id = record["chunk_id"].strip()
                if chunk_id in ids:
                    raise VectorIndexError(f"chunk_id dupliqué ligne {line_number}: {chunk_id}")
                ids.add(chunk_id)
                records.append(record)
    except (OSError, UnicodeError) as exc:
        raise VectorIndexError(f"lecture impossible: {type(exc).__name__}: {exc}") from exc
    if not records:
        raise VectorIndexError("aucun chunk valide à indexer")
    return records


def load_embedding_model(model_name: str):
    LOGGER.info("Chargement du modèle d'embedding : %s", model_name)
    try:
        from sentence_transformers import SentenceTransformer
        try:
            return SentenceTransformer(model_name, local_files_only=True)
        except Exception:
            LOGGER.info("Modèle absent ou incomplet dans le cache; téléchargement initial.")
            return SentenceTransformer(model_name)
    except Exception as exc:
        raise VectorIndexError(
            "chargement du modèle impossible; vérifiez la connexion du premier "
            f"téléchargement ou le cache local: {type(exc).__name__}: {exc}"
        ) from exc


def encode_texts(model: Any, texts: list[str], batch_size: int) -> list[list[float]]:
    if not texts or any(not str(text).strip() for text in texts):
        raise VectorIndexError("la liste des textes contient une valeur vide")
    if batch_size < 1:
        raise VectorIndexError("le batch size doit être supérieur ou égal à 1")
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=True,
        normalize_embeddings=True,
    )
    converted = vectors.tolist() if hasattr(vectors, "tolist") else list(vectors)
    converted = [list(map(float, vector)) for vector in converted]
    if len(converted) != len(texts):
        raise VectorIndexError("le nombre d'embeddings ne correspond pas aux chunks")
    dimensions = {len(vector) for vector in converted}
    if not dimensions or 0 in dimensions or len(dimensions) != 1:
        raise VectorIndexError("dimensions d'embedding absentes ou incohérentes")
    if len(converted) >= 4:
        signatures = {tuple(round(value, 6) for value in vector) for vector in converted}
        if len(signatures) < max(2, len(converted) // 2):
            raise VectorIndexError(
                "effondrement des embeddings détecté; vérifiez que le tokenizer du "
                "modèle est intégralement présent dans le cache"
            )
    return converted


def chroma_metadata(
    record: dict[str, Any], model_name: str, dimension: int
) -> dict[str, str | int | float | bool]:
    source = record["metadata"]
    values: dict[str, Any] = {
        "article_id": record["article_id"],
        **{key: source.get(key) for key in REQUIRED_METADATA},
        "embedding_model": model_name,
        "embedding_dimension": dimension,
    }
    compatible: dict[str, str | int | float | bool] = {}
    for key, value in values.items():
        if value is None:
            compatible[key] = ""
        elif isinstance(value, (str, int, float, bool)):
            compatible[key] = value
        else:
            compatible[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return compatible


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    try:
        temporary.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def directory_size(path: Path) -> int:
    return sum(item.stat().st_size for item in Path(path).rglob("*") if item.is_file())


def make_index_group_writable(path: Path) -> None:
    """Autorise les lecteurs Chroma du groupe partagé à ouvrir SQLite."""
    root = Path(path)
    for item in [root, *root.rglob("*")]:
        mode = item.stat().st_mode
        group_permissions = 0o070 if item.is_dir() else 0o060
        item.chmod(mode | group_permissions)


def _replace_index_safely(temporary: Path, final: Path) -> None:
    # Un nom unique évite qu'une ancienne sauvegarde verrouillée par Chroma ou
    # par un montage Windows bloque la publication du nouvel index.
    backup = final.with_name(
        f"{final.name}_previous_{os.getpid()}_{time.time_ns()}"
    )
    moved_old = False
    try:
        if final.exists():
            final.rename(backup)
            moved_old = True
        temporary.rename(final)
    except Exception:
        if moved_old and backup.exists() and not final.exists():
            backup.rename(final)
        raise
    if backup.exists():
        try:
            shutil.rmtree(backup)
        except OSError as exc:
            # Le nouvel index est déjà publié. Une sauvegarde impossible à
            # nettoyer ne doit pas invalider une construction réussie.
            LOGGER.warning(
                "Ancien index conservé temporairement (%s): %s", backup, exc
            )


def release_chroma_client(client: Any) -> None:
    """Libère notamment le verrou SQLite conservé par Chroma sous Windows."""
    try:
        system = getattr(client, "_system", None)
        if system is not None:
            system.stop()
        try:
            from chromadb.api.client import SharedSystemClient
            SharedSystemClient.clear_system_cache()
        except (ImportError, AttributeError):
            pass
    finally:
        gc.collect()


def _add_in_batches(collection: Any, records: list[dict[str, Any]], vectors: list[list[float]], model_name: str, dimension: int, batch_size: int) -> None:
    for start in range(0, len(records), batch_size):
        batch = records[start : start + batch_size]
        collection.add(
            ids=[record["chunk_id"] for record in batch],
            documents=[record["text"] for record in batch],
            embeddings=vectors[start : start + batch_size],
            metadatas=[chroma_metadata(record, model_name, dimension) for record in batch],
        )


def build_index(
    chunks_path: Path = CHUNKS_FILE,
    chroma_path: Path = CHROMA_PATH,
    manifest_path: Path = MANIFEST_PATH,
    model_name: str = EMBEDDING_MODEL,
    collection_name: str = CHROMA_COLLECTION,
    batch_size: int = EMBEDDING_BATCH_SIZE,
    model: Any | None = None,
    client_factory: Any | None = None,
) -> dict[str, Any]:
    records = load_chunks(chunks_path)
    validate_vector_store_permissions(Path(chroma_path).parent)
    model = model or load_embedding_model(model_name)
    embedding_started = time.perf_counter()
    vectors = encode_texts(model, [record["text"] for record in records], batch_size)
    embedding_duration = time.perf_counter() - embedding_started
    dimension = len(vectors[0])

    temporary = Path(chroma_path).with_name(Path(chroma_path).name + "_tmp")
    if temporary.exists():
        shutil.rmtree(temporary)
    temporary.parent.mkdir(parents=True, exist_ok=True)
    if client_factory is None:
        try:
            import chromadb
            client_factory = chromadb.PersistentClient
        except Exception as exc:
            raise VectorIndexError(f"ChromaDB indisponible: {exc}") from exc

    index_started = time.perf_counter()
    client = client_factory(path=str(temporary))
    collection = client.get_or_create_collection(
        name=collection_name, metadata={"hnsw:space": "cosine"}
    )
    try:
        _add_in_batches(collection, records, vectors, model_name, dimension, batch_size)
        if collection.count() != len(records):
            raise VectorIndexError(
                f"index temporaire incomplet: {collection.count()} / {len(records)}"
            )
    except Exception:
        release_chroma_client(client)
        del collection, client
        if temporary.exists():
            shutil.rmtree(temporary)
        raise
    release_chroma_client(client)
    del collection, client
    _replace_index_safely(temporary, Path(chroma_path))
    make_index_group_writable(Path(chroma_path))
    index_duration = time.perf_counter() - index_started

    manifest = {
        "collection_name": collection_name,
        "embedding_model": model_name,
        "embedding_dimension": dimension,
        "chunk_count": len(records),
        "article_count": len({record["article_id"] for record in records}),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_chunks_file": str(Path(chunks_path).resolve().relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "source_chunks_sha256": sha256_file(chunks_path),
        "normalized_embeddings": True,
        "batch_size": batch_size,
        "chroma_path": str(Path(chroma_path).resolve().relative_to(PROJECT_ROOT)).replace("\\", "/"),
    }
    write_manifest(manifest_path, manifest)
    manifest["embedding_duration_seconds"] = embedding_duration
    manifest["indexing_duration_seconds"] = index_duration
    manifest["chroma_size_bytes"] = directory_size(chroma_path)
    return manifest


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    try:
        result = build_index()
    except (VectorIndexError, OSError) as exc:
        LOGGER.error("INDEXATION ÉCHOUÉE - %s", exc)
        return 1
    LOGGER.info("Modèle: %s", result["embedding_model"])
    LOGGER.info("Dimension: %d", result["embedding_dimension"])
    LOGGER.info("Chunks chargés/indexés: %d/%d", result["chunk_count"], result["chunk_count"])
    LOGGER.info("Articles distincts: %d", result["article_count"])
    LOGGER.info("Batch size: %d", result["batch_size"])
    LOGGER.info("Durée embeddings: %.2f s", result["embedding_duration_seconds"])
    LOGGER.info("Durée indexation: %.2f s", result["indexing_duration_seconds"])
    LOGGER.info("Taille Chroma: %d octets", result["chroma_size_bytes"])
    LOGGER.info("Index: %s", CHROMA_PATH)
    LOGGER.info("Manifeste: %s", MANIFEST_PATH)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
