"""Contrôles statiques du DAG sans importer ni démarrer Airflow."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DAG_PATH = PROJECT_ROOT / "services" / "airflow" / "dags" / "sage_kb_pipeline.py"
COMPOSE_PATH = PROJECT_ROOT / "services" / "airflow" / "docker-compose.yml"


class AirflowDagStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = DAG_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.compose = COMPOSE_PATH.read_text(encoding="utf-8")

    def test_expected_task_ids_are_declared(self) -> None:
        expected = {
            "collect_and_scrape", "validate_raw_data", "preprocess_data",
            "validate_final_dataset", "route_postgres",
            "import_sage_articles_to_postgres", "verify_sage_articles",
            "chunk_articles", "validate_chunks",
            "build_vector_index", "validate_vector_index", "archive_dataset",
        }
        task_ids = {
            keyword.value.value
            for node in ast.walk(self.tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            for decorator in node.decorator_list
            if isinstance(decorator, ast.Call)
            for keyword in decorator.keywords
            if keyword.arg == "task_id" and isinstance(keyword.value, ast.Constant)
        }
        self.assertEqual(task_ids, expected)

    def test_manual_parameters_are_present(self) -> None:
        for name in (
            "start_page", "end_page", "request_delay", "headless",
            "skip_scraping", "skip_indexing", "skip_postgres", "embedding_model",
            "embedding_batch_size", "chroma_collection",
        ):
            self.assertIn(f'"{name}": Param(', self.source)

    def test_chain_order_includes_postgres_branch(self) -> None:
        normalized = " ".join(self.source.split())
        prefix = (
            "collect_and_scrape >> validate_raw_data >> preprocess_data >> "
            "validate_final_dataset >> route_postgres"
        )
        postgres_path = (
            "route_postgres >> import_sage_articles_to_postgres >> "
            "verify_sage_articles >> chunk_articles"
        )
        rag_suffix = (
            "chunk_articles >> validate_chunks >> "
            "build_vector_index >> validate_vector_index >> archive_dataset"
        )
        self.assertIn(prefix, normalized)
        self.assertIn(postgres_path, normalized)
        self.assertIn("route_postgres >> chunk_articles", normalized)
        self.assertIn(rag_suffix, normalized)

    def test_dag_contains_no_windows_project_path(self) -> None:
        self.assertIn('os.getenv("SAGE_PROJECT_ROOT", "/opt/airflow/project")', self.source)
        self.assertNotIn("C:\\", self.source)

    def test_compose_persists_data_model_cache_and_selenium(self) -> None:
        for value in (
            "../../:/opt/airflow/project",
            "SAGE_PROJECT_ROOT: /opt/airflow/project",
            "airflow-huggingface-cache:/opt/airflow/.cache/huggingface",
            "HF_HOME: /opt/airflow/.cache/huggingface",
            "selenium-chrome:",
            "http://selenium-chrome:4444/wd/hub",
            "sagecare-postgres:",
            "@sagecare-postgres:5432/",
        ):
            self.assertIn(value, self.compose)


if __name__ == "__main__":
    unittest.main()
