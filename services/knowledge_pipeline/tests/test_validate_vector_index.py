import json
import tempfile
import unittest
from pathlib import Path

from services.knowledge_pipeline.embeddings.build_vector_index import REQUIRED_METADATA, sha256_file
from services.knowledge_pipeline.validation.validate_vector_index import (
    evaluate_fixture,
    fixture_is_applicable,
    validate_exact_chunk_retrieval,
    validate_dynamic_query,
    validate_semantic_article_retrieval,
    validate_vector_index,
)


URL = "https://example.test/article/1"
METADATA = {
    "article_id": "article-1",
    "probleme": "Erreur réelle de connexion SQL",
    "produit": "Sage Comptabilité",
    "section": "solution",
    "chunk_index": 1,
    "total_chunks": 1,
    "type_document": "erreur_solution",
    "mots_cles": "sql, connexion",
    "source_url": URL,
    "question_possible": "Comment corriger la connexion SQL ?",
    "embedding_model": "fake-model",
    "embedding_dimension": 2,
}
DOCUMENT = "Problème de connexion SQL. Solution réellement présente."
RESULT = {
    "chunk_id": "chunk-1",
    "text": DOCUMENT,
    "metadata": METADATA,
    "distance": 0.01,
}


class FakeModel:
    def encode(self, texts, **_kwargs):
        return [[0.1, 0.2] for _ in texts]


class FakeCollection:
    def count(self):
        return 1

    def get(self, include):
        return {"ids": ["chunk-1"], "documents": [DOCUMENT], "metadatas": [METADATA]}

    def query(self, **_kwargs):
        return {
            "ids": [["chunk-1"]],
            "documents": [[DOCUMENT]],
            "metadatas": [[METADATA]],
            "distances": [[0.01]],
        }


class MissingExactCollection(FakeCollection):
    def query(self, **_kwargs):
        return {
            "ids": [["other-chunk"]],
            "documents": [["Autre document"]],
            "metadatas": [[{**METADATA, "article_id": "other-article"}]],
            "distances": [[0.8]],
        }


class EmptyCollection(FakeCollection):
    def count(self):
        return 0

    def get(self, include):
        return {"ids": [], "documents": [], "metadatas": []}

    def query(self, **_kwargs):
        return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}


class FakeClient:
    def get_collection(self, name):
        return FakeCollection()


def fake_client_factory(path):
    return FakeClient()


class VectorValidationTests(unittest.TestCase):
    def test_fixture_applicable_and_found(self):
        fixture = {"query": "connexion", "expected_terms": ["SQL"]}
        self.assertTrue(fixture_is_applicable(fixture, [DOCUMENT], [METADATA]))
        self.assertEqual(evaluate_fixture(fixture, [RESULT]), [])

    def test_fixture_applicable_but_missing_from_results(self):
        fixture = {"query": "connexion", "expected_terms": ["SQL"]}
        unrelated_metadata = {
            **METADATA,
            "probleme": "Autre sujet",
            "mots_cles": "",
            "question_possible": "Autre question",
        }
        unrelated = {
            **RESULT,
            "text": "Contenu sans le terme attendu",
            "metadata": unrelated_metadata,
        }
        errors = evaluate_fixture(fixture, [unrelated])
        self.assertTrue(errors)
        self.assertIn("résultats retournés", errors[0])

    def test_fixture_not_applicable(self):
        fixture = {"query": "index", "expected_terms": ["index", "2236"]}
        self.assertFalse(fixture_is_applicable(fixture, [DOCUMENT], [METADATA]))

    def test_dynamic_query_finds_same_article(self):
        source = {"article_id": "article-1", "metadata": {"probleme": "connexion SQL"}}
        self.assertEqual(validate_dynamic_query(source, [RESULT]), [])

    def test_exact_chunk_retrieval_finds_expected_chunk(self):
        source = {
            "chunk_id": "chunk-1", "article_id": "article-1", "text": DOCUMENT
        }
        result = validate_exact_chunk_retrieval(FakeCollection(), FakeModel(), source)
        self.assertTrue(result.passed)
        self.assertEqual(result.category, "technical")
        self.assertEqual(result.rank, 1)

    def test_exact_chunk_missing_is_technical_error(self):
        source = {
            "chunk_id": "chunk-1", "article_id": "article-1", "text": DOCUMENT
        }
        result = validate_exact_chunk_retrieval(
            MissingExactCollection(), FakeModel(), source
        )
        self.assertFalse(result.passed)
        self.assertEqual(result.category, "technical")

    def test_semantic_query_missing_article_is_warning(self):
        source = {
            "chunk_id": "chunk-1", "article_id": "article-1", "text": DOCUMENT
        }
        unrelated = {
            **RESULT,
            "chunk_id": "other-chunk",
            "metadata": {**METADATA, "article_id": "other-article"},
        }
        result = validate_semantic_article_retrieval(source, [unrelated])
        self.assertFalse(result.passed)
        self.assertEqual(result.category, "warning")

    def test_semantic_query_finds_article(self):
        source = {
            "chunk_id": "chunk-1", "article_id": "article-1", "text": DOCUMENT
        }
        result = validate_semantic_article_retrieval(source, [RESULT])
        self.assertTrue(result.passed)
        self.assertEqual(result.category, "semantic")

    def test_empty_collection_is_technical_error(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            chroma = root / "chroma"
            chroma.mkdir()
            chunks, manifest, fixtures = self._write_index_files(root)

            class EmptyClient:
                def get_collection(self, name):
                    return EmptyCollection()

            with self.assertRaisesRegex(RuntimeError, "collection Chroma vide"):
                validate_vector_index(
                    chroma_path=chroma,
                    manifest_path=manifest,
                    chunks_path=chunks,
                    fixtures_path=fixtures,
                    model=FakeModel(),
                    client_factory=lambda path: EmptyClient(),
                )

    def _write_index_files(self, root):
        chunks = root / "chunks.jsonl"
        source_metadata = {key: METADATA[key] for key in REQUIRED_METADATA}
        record = {
            "chunk_id": "chunk-1", "article_id": "article-1",
            "text": DOCUMENT, "metadata": source_metadata,
        }
        chunks.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest = root / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "collection_name": "test", "embedding_model": "fake-model",
                    "embedding_dimension": 2, "chunk_count": 1, "article_count": 1,
                    "source_chunks_sha256": sha256_file(chunks), "chroma_path": "chroma",
                }
            ),
            encoding="utf-8",
        )
        fixtures = root / "fixtures.json"
        fixtures.write_text("[]", encoding="utf-8")
        return chunks, manifest, fixtures

    def test_technical_index_valid_with_multiple_skipped_fixtures(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            chroma = root / "chroma"
            chroma.mkdir()
            chunks = root / "chunks.jsonl"
            source_metadata = {key: METADATA[key] for key in REQUIRED_METADATA}
            record = {
                "chunk_id": "chunk-1",
                "article_id": "article-1",
                "text": DOCUMENT,
                "metadata": source_metadata,
            }
            chunks.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "collection_name": "test",
                        "embedding_model": "fake-model",
                        "embedding_dimension": 2,
                        "chunk_count": 1,
                        "article_count": 1,
                        "source_chunks_sha256": sha256_file(chunks),
                        "chroma_path": "chroma",
                    }
                ),
                encoding="utf-8",
            )
            fixtures = root / "fixtures.json"
            fixtures.write_text(
                json.dumps(
                    [
                        {"query": "index", "expected_terms": ["index", "2236"]},
                        {"query": "bilan", "expected_terms": ["bilan", "ouverture"]},
                    ]
                ),
                encoding="utf-8",
            )
            metrics = validate_vector_index(
                chroma_path=chroma,
                manifest_path=manifest,
                chunks_path=chunks,
                fixtures_path=fixtures,
                model=FakeModel(),
                client_factory=fake_client_factory,
            )
            self.assertEqual(metrics["technical_errors"], 0)
            self.assertEqual(metrics["tests_skipped"], 2)
            self.assertEqual(metrics["warnings"], 2)


if __name__ == "__main__":
    unittest.main()
