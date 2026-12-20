from __future__ import annotations

import unittest

from services.knowledge_pipeline.preprocessing.preprocess_sage_kb import (
    FORBIDDEN_ARTIFICIAL_TEXTS,
    ProcessedArticle,
    build_rag_text,
    compact_text_key,
    extract_cause,
    extract_solution,
    process_row,
    remove_duplicates,
    repair_broken_headings,
)


def raw_row(**overrides: str) -> dict[str, str]:
    row = {
        "titre_liste": "Résoudre un problème Sage",
        "titre_article": "Résoudre un problème Sage",
        "url": "https://fr-kb.sage.com/view?solutionid=100&page=1&position=0",
        "cause": "",
        "resolution": "",
        "contenu_complet": "",
    }
    row.update(overrides)
    return row


def article(url: str, title: str = "Titre proche") -> ProcessedArticle:
    value = ProcessedArticle(
        original_index=2,
        probleme=title,
        produit="Sage / ERP",
        cause_probable="",
        solution="Solution réelle",
        etapes_resolution="",
        mots_cles="",
        question_possible="",
        type_document="guide",
        source_url=url,
        texte_rag="",
    )
    value.texte_rag = build_rag_text(value)
    return value


class SagePreprocessingTests(unittest.TestCase):
    def test_repairs_fragmented_resolution_heading(self) -> None:
        self.assertIn("Résolution", repair_broken_headings("R\n  ésolution\nTexte"))

    def test_repairs_fragmented_summary_heading(self) -> None:
        self.assertIn("RÉSUMÉ", repair_broken_headings(" R \n ÉSUMÉ \nTexte"))

    def test_extracts_resolution_after_fragmented_heading_and_early_navigation(self) -> None:
        content = "SERVICES ET ASSISTANCE\nR\nésolution\nSolution utile"
        self.assertEqual(extract_solution(raw_row(contenu_complet=content)), "Solution utile")

    def test_resolution_stops_before_feedback_marker(self) -> None:
        content = "Résolution\nSolution utile\nEst-ce que cela a aidé ?\nOui Non"
        self.assertEqual(extract_solution(raw_row(contenu_complet=content)), "Solution utile")

    def test_missing_cause_stays_empty(self) -> None:
        row = raw_row(contenu_complet="Résolution\nSolution utile")
        self.assertEqual(extract_cause(row), "")

    def test_solution_without_steps_is_valid(self) -> None:
        row = raw_row(contenu_complet="Résolution\nRedémarrer le service.")
        processed = process_row(row, 2)
        self.assertEqual(processed.rejet_raison, "")
        self.assertTrue(processed.solution)
        self.assertFalse(processed.etapes_resolution)

    def test_explicit_steps_without_general_solution_are_valid(self) -> None:
        row = raw_row(contenu_complet="Étapes\n1. Ouvrir le menu\n2. Cliquer sur Valider")
        processed = process_row(row, 2)
        self.assertEqual(processed.rejet_raison, "")
        self.assertFalse(processed.solution)
        self.assertTrue(processed.etapes_resolution)

    def test_similar_titles_with_different_urls_are_kept(self) -> None:
        articles = [
            article("https://example.test/a?solutionid=1", "Erreur connexion"),
            article("https://example.test/a?solutionid=2", "Erreur de connexion"),
        ]
        valid, rejected = remove_duplicates(articles)
        self.assertEqual(len(valid), 2)
        self.assertEqual(rejected, [])

    def test_same_solutionid_is_deduplicated(self) -> None:
        articles = [
            article("https://fr-kb.sage.com/view?solutionid=42&page=1&position=0"),
            article("https://FR-KB.SAGE.COM/view?position=7&solutionid=42&page=5"),
        ]
        valid, rejected = remove_duplicates(articles)
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(rejected), 1)
        self.assertEqual(rejected[0].rejet_raison, "Doublon URL")

    def test_rag_text_omits_empty_sections_and_duplicate_steps(self) -> None:
        value = article("https://example.test/a?solutionid=1")
        value.etapes_resolution = value.solution
        text = build_rag_text(value)
        self.assertNotIn("## Cause probable", text)
        self.assertNotIn("## Étapes de résolution", text)
        self.assertIn("## Solution", text)

    def test_artificial_texts_are_removed(self) -> None:
        row = raw_row(
            cause="Cause non précisée dans l’article.",
            contenu_complet="Résolution\nSolution utile",
        )
        processed = process_row(row, 2)
        combined = compact_text_key(processed.texte_rag)
        self.assertFalse(any(value in combined for value in FORBIDDEN_ARTIFICIAL_TEXTS))


if __name__ == "__main__":
    unittest.main()
