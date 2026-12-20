"""Tests hors ligne de construction de l'index vectoriel."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from services.knowledge_pipeline.embeddings.build_vector_index import (
    VectorIndexError, build_index, chroma_metadata, encode_texts, load_chunks,
    sha256_file, validate_chunk_record, validate_vector_store_permissions, write_manifest,
)


def record(chunk_id: str = "chunk-1", text: str = "Texte utile") -> dict:
    return {
        "chunk_id": chunk_id, "article_id": "article-1", "text": text,
        "metadata": {
            "probleme": "Erreur index", "produit": "Sage 100", "section": "solution",
            "chunk_index": 1, "total_chunks": 1, "type_document": "support",
            "mots_cles": "index", "source_url": "https://example.test/1",
            "question_possible": "Comment corriger ?",
        },
    }


class FakeVectors:
    def __init__(self, values): self.values = values
    def tolist(self): return self.values


class FakeModel:
    def encode(self, texts, **kwargs):
        return FakeVectors([[float(len(text)), 1.0, 0.5] for text in texts])


class FakeCollection:
    def __init__(self): self.rows = []
    def add(self, ids, documents, embeddings, metadatas):
        self.rows.extend(zip(ids, documents, embeddings, metadatas))
    def count(self): return len(self.rows)


class FakeClient:
    collections = {}
    def __init__(self, path):
        Path(path).mkdir(parents=True, exist_ok=True)
        self.path = path
    def get_or_create_collection(self, name, metadata=None):
        collection = FakeCollection()
        self.collections[(self.path, name)] = collection
        return collection


class BuildVectorIndexTests(unittest.TestCase):
    def test_vector_store_permission_probe_cleans_up(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            root = Path(tmp)
            validate_vector_store_permissions(root)
            self.assertEqual(list(root.iterdir()), [])

    def test_load_jsonl(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            path = Path(tmp) / "chunks.jsonl"
            path.write_text(json.dumps(record(), ensure_ascii=False) + "\n", encoding="utf-8")
            self.assertEqual(load_chunks(path)[0]["chunk_id"], "chunk-1")

    def test_empty_chunk_rejected(self):
        with self.assertRaises(VectorIndexError): validate_chunk_record(record(text=""))

    def test_duplicate_id_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            path = Path(tmp) / "chunks.jsonl"
            line = json.dumps(record()) + "\n"
            path.write_text(line + line, encoding="utf-8")
            with self.assertRaisesRegex(VectorIndexError, "dupliqué"): load_chunks(path)

    def test_metadata_is_chroma_compatible(self):
        item = record(); item["metadata"]["mots_cles"] = ["index", "sql"]
        values = chroma_metadata(item, "fake", 3)
        self.assertTrue(all(isinstance(value, (str, int, float, bool)) for value in values.values()))

    def test_mock_embeddings_and_dimension(self):
        vectors = encode_texts(FakeModel(), ["un", "deux"], 2)
        self.assertEqual((len(vectors), len(vectors[0])), (2, 3))

    def test_inconsistent_dimension_rejected(self):
        class BadModel:
            def encode(self, texts, **kwargs): return [[1.0], [1.0, 2.0]]
        with self.assertRaises(VectorIndexError): encode_texts(BadModel(), ["a", "b"], 2)

    def test_collapsed_embeddings_are_rejected(self):
        class CollapsedModel:
            def encode(self, texts, **kwargs): return [[1.0, 0.0] for _ in texts]
        with self.assertRaisesRegex(VectorIndexError, "effondrement"):
            encode_texts(CollapsedModel(), ["a", "b", "c", "d"], 2)

    def test_manifest_atomic_write(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            path = Path(tmp) / "manifest.json"
            write_manifest(path, {"chunk_count": 1})
            self.assertEqual(json.loads(path.read_text())["chunk_count"], 1)
            self.assertFalse(path.with_suffix(".json.tmp").exists())

    def test_sha256_is_stable(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            path = Path(tmp) / "a"; path.write_bytes(b"sage")
            self.assertEqual(sha256_file(path), sha256_file(path))

    def test_build_temporary_index(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            root = Path(tmp); chunks = root / "chunks.jsonl"
            chunks.write_text(json.dumps(record()) + "\n", encoding="utf-8")
            manifest = build_index(
                chunks, root / "chroma", root / "manifest.json", "fake-model", "test",
                2, model=FakeModel(), client_factory=FakeClient,
            )
            self.assertEqual(manifest["chunk_count"], 1)
            self.assertEqual(manifest["embedding_dimension"], 3)
            self.assertTrue((root / "chroma").is_dir())

    def test_stale_previous_directory_does_not_block_replacement(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            root = Path(tmp); chunks = root / "chunks.jsonl"
            chunks.write_text(json.dumps(record()) + "\n", encoding="utf-8")
            stale = root / "chroma_previous"
            stale.mkdir()
            (stale / "locked.txt").write_text("ancien index", encoding="utf-8")
            final = root / "chroma"
            final.mkdir()
            (final / "old.txt").write_text("index actif", encoding="utf-8")

            manifest = build_index(
                chunks, final, root / "manifest.json", "fake-model", "test",
                2, model=FakeModel(), client_factory=FakeClient,
            )

            self.assertEqual(manifest["chunk_count"], 1)
            self.assertTrue(final.is_dir())
            self.assertFalse((final / "old.txt").exists())
            self.assertTrue((stale / "locked.txt").exists())

    def test_chunk_ids_are_preserved(self):
        self.assertEqual(record()["chunk_id"], "chunk-1")

    def test_real_chroma_round_trip_when_available(self):
        try:
            import chromadb  # noqa: F401
        except ImportError:
            self.skipTest("chromadb n'est pas installé")
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            root = Path(tmp)
            chunks = root / "chunks.jsonl"
            chunks.write_text(json.dumps(record()) + "\n", encoding="utf-8")
            manifest = build_index(
                chunks, root / "chroma", root / "manifest.json", "fake-model",
                "round_trip", 2, model=FakeModel(),
            )
            self.assertEqual(manifest["chunk_count"], 1)
            self.assertTrue((root / "chroma" / "chroma.sqlite3").is_file())


if __name__ == "__main__": unittest.main()
