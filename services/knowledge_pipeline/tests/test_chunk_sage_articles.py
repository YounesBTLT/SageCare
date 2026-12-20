"""Tests unitaires du découpage sémantique Sage."""

from __future__ import annotations

import unittest

from services.knowledge_pipeline.chunking.chunk_sage_articles import MAX_CHUNK_CHARS, create_article_chunks, normalize_text_for_chunking, parse_rag_sections


def article(**overrides: str) -> dict[str, str]:
    row = {
        "id": "sage-001", "probleme": "Erreur lors de l'ouverture du dossier",
        "produit": "Sage 100", "cause_probable": "",
        "solution": "Redémarrer le service Sage puis rouvrir le dossier.",
        "etapes_resolution": "", "mots_cles": "service, dossier",
        "question_possible": "Comment rouvrir le dossier ?",
        "type_document": "Article de support",
        "source_url": "https://example.test/article/1", "texte_rag": "",
    }
    row.update(overrides)
    return row


class ChunkSageArticlesTests(unittest.TestCase):
    def test_short_article(self) -> None:
        chunks = create_article_chunks(article())
        self.assertEqual((len(chunks), chunks[0]["metadata"]["section"]), (1, "solution"))

    def test_cause_solution_steps(self) -> None:
        chunks = create_article_chunks(article(cause_probable="Le service est arrêté. " * 12, etapes_resolution="1. Ouvrir les services\n2. Démarrer Sage"))
        sections = {chunk["metadata"]["section"] for chunk in chunks}
        self.assertTrue({"cause_probable", "solution", "etapes_resolution"} <= sections)

    def test_long_solution(self) -> None:
        value = " ".join(f"Phrase numéro {i} décrivant précisément la correction à appliquer." for i in range(100))
        chunks = create_article_chunks(article(solution=value))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk["text"]) <= MAX_CHUNK_CHARS for chunk in chunks))

    def test_numbered_steps(self) -> None:
        chunks = create_article_chunks(article(etapes_resolution="1. Fermer Sage\n2. Relancer le service\n3. Rouvrir Sage"))
        steps = [c for c in chunks if c["metadata"]["section"] == "etapes_resolution"]
        self.assertIn("2. Relancer le service", steps[0]["text"])

    def test_short_cause_is_fused(self) -> None:
        chunks = create_article_chunks(article(cause_probable="Service arrêté."))
        self.assertEqual(len(chunks), 1)
        self.assertIn("Service arrêté", chunks[0]["text"])

    def test_identical_solution_steps_not_duplicated(self) -> None:
        value = "1. Fermer l'application\n2. Redémarrer le service"
        chunks = create_article_chunks(article(solution=value, etapes_resolution=value))
        self.assertEqual(len(chunks), 1)

    def test_incomplete_markdown_falls_back(self) -> None:
        chunks = create_article_chunks(article(texte_rag="# Titre sans sections reconnues"))
        self.assertIn("Redémarrer le service", chunks[0]["text"])

    def test_markdown_accents(self) -> None:
        sections = parse_rag_sections("## Problème\nÉchec d'accès\n\n## Solution\nRéinstaller.")
        self.assertEqual(sections, {"probleme": "Échec d'accès", "solution": "Réinstaller."})

    def test_windows_path_preserved(self) -> None:
        value = r"Copier C:\ProgramData\Sage\settings.xml puis relancer Sage."
        self.assertIn(r"C:\ProgramData\Sage\settings.xml", create_article_chunks(article(solution=value))[0]["text"])

    def test_deterministic_ids(self) -> None:
        self.assertEqual(create_article_chunks(article()), create_article_chunks(article()))
        self.assertEqual(create_article_chunks(article())[0]["chunk_id"], "sage-001_chunk_001")

    def test_source_url(self) -> None:
        self.assertEqual(create_article_chunks(article())[0]["metadata"]["source_url"], "https://example.test/article/1")

    def test_no_empty_chunk(self) -> None:
        chunks = create_article_chunks(article(solution="", probleme="Incident connu"))
        self.assertTrue(chunks and all(chunk["text"].strip() for chunk in chunks))

    def test_no_artificial_placeholders(self) -> None:
        text = " ".join(c["text"] for c in create_article_chunks(article()))
        for forbidden in ("Cause non précisée", "Non détaillées", "Non précisés"):
            self.assertNotIn(forbidden, text)

    def test_unicode_whitespace_normalization(self) -> None:
        self.assertEqual(normalize_text_for_chunking("  Résolution\tfiable  "), "Résolution fiable")


if __name__ == "__main__":
    unittest.main()
