"""Tests hors ligne de recherche vectorielle."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from services.knowledge_pipeline.embeddings.build_vector_index import VectorIndexError
from services.knowledge_pipeline.embeddings.search_vector_index import build_where, search_index
from services.knowledge_pipeline.tests.test_build_vector_index import FakeModel


class QueryCollection:
    last_arguments = None
    def query(self, **kwargs):
        self.last_arguments = kwargs
        return {
            "ids": [["chunk-1"]], "documents": [["Solution index -2236"]],
            "metadatas": [[{"probleme": "Erreur index", "produit": "Sage 100", "section": "solution", "source_url": "https://example.test/1"}]],
            "distances": [[0.12]],
        }


class QueryClient:
    collection = QueryCollection()
    def __init__(self, path): self.path = path
    def get_collection(self, name): return self.collection


class SearchVectorIndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "manifest.json"
        self.manifest.write_text(json.dumps({
            "collection_name": "test", "embedding_model": "fake-model",
            "embedding_dimension": 3, "chunk_count": 1, "chroma_path": "chroma",
        }), encoding="utf-8")

    def tearDown(self): self.tmp.cleanup()

    def search(self, **kwargs):
        return search_index(
            "erreur index", manifest_path=self.manifest, chroma_path=self.root / "chroma",
            model=FakeModel(), client_factory=QueryClient, expected_model="fake-model", **kwargs,
        )

    def test_top_k_search(self):
        result = self.search(top_k=5)
        self.assertEqual(result[0]["chunk_id"], "chunk-1")

    def test_product_filter(self):
        self.search(produit="Sage 100")
        self.assertEqual(QueryClient.collection.last_arguments["where"], {"produit": "Sage 100"})

    def test_section_filter(self):
        self.search(section="solution")
        self.assertEqual(QueryClient.collection.last_arguments["where"], {"section": "solution"})

    def test_combined_filter(self):
        self.assertEqual(build_where("Sage 100", "solution"), {"$and": [{"produit": "Sage 100"}, {"section": "solution"}]})

    def test_source_url_is_preserved(self):
        self.assertEqual(self.search()[0]["metadata"]["source_url"], "https://example.test/1")

    def test_manifest_model_mismatch_is_clear(self):
        with self.assertRaisesRegex(VectorIndexError, "ne correspond pas"):
            search_index(
                "test", manifest_path=self.manifest, chroma_path=self.root,
                model=FakeModel(), client_factory=QueryClient, expected_model="other-model",
            )

    def test_empty_query_rejected(self):
        with self.assertRaises(VectorIndexError):
            search_index("", manifest_path=self.manifest)


if __name__ == "__main__": unittest.main()
