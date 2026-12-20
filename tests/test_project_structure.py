from __future__ import annotations

import ast
import csv
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAG_COLUMNS = {
    "id",
    "probleme",
    "produit",
    "cause_probable",
    "solution",
    "etapes_resolution",
    "mots_cles",
    "question_possible",
    "type_document",
    "source_url",
    "texte_rag",
}


class ProjectStructureTests(unittest.TestCase):
    def test_required_directories_exist(self) -> None:
        for name in (
            "apps",
            "services",
            "shared",
            "infrastructure",
            "database",
            "data",
            "docs",
            "tests",
        ):
            self.assertTrue((PROJECT_ROOT / name).is_dir(), name)

    def test_python_sources_are_syntactically_valid(self) -> None:
        roots = ("apps/backend", "services/knowledge_pipeline", "tests")
        for root in roots:
            for path in (PROJECT_ROOT / root).rglob("*.py"):
                ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_knowledge_pipeline_directories_exist(self) -> None:
        pipeline_root = PROJECT_ROOT / "services" / "knowledge_pipeline"
        for name in (
            "scraping", "validation", "preprocessing", "chunking",
            "embeddings", "pipeline",
        ):
            self.assertTrue((pipeline_root / name).is_dir(), name)

        self.assertTrue((pipeline_root / "tests").is_dir())
        self.assertTrue(
            (pipeline_root / "tests" / "fixtures" / "retrieval_queries.json").is_file()
        )

    def test_application_directories_exist(self) -> None:
        self.assertTrue((PROJECT_ROOT / "apps" / "backend" / "app").is_dir())
        self.assertTrue((PROJECT_ROOT / "apps" / "backend" / "tests").is_dir())
        self.assertTrue((PROJECT_ROOT / "apps" / "frontend" / "src").is_dir())

    def test_pipeline_data_files_exist(self) -> None:
        raw = PROJECT_ROOT / "data/raw/sage_articles_extraits.csv"
        processed = PROJECT_ROOT / "data/processed"
        if not raw.exists() and not any(processed.glob("*.csv")):
            self.skipTest("Données locales du pipeline absentes")
        self.assertTrue(raw.is_file())
        for name in (
            "sage_articles_rag.csv",
            "sage_articles_rejected.csv",
        ):
            self.assertTrue((processed / name).is_file(), name)

    def test_rag_csv_schema(self) -> None:
        path = PROJECT_ROOT / "data/processed/sage_articles_rag.csv"
        if not path.exists():
            self.skipTest("Dataset RAG local absent")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            columns = set(csv.DictReader(stream).fieldnames or [])
        self.assertTrue(RAG_COLUMNS.issubset(columns))


if __name__ == "__main__":
    unittest.main()
