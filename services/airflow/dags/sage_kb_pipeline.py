"""DAG manuel complet de construction du dataset RAG Sage KnowledgeBase."""

from __future__ import annotations

import os
import logging
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from airflow.sdk import DAG, Param, get_current_context, task


PROJECT_ROOT = Path(
    os.getenv("SAGE_PROJECT_ROOT", "/opt/airflow/project")
).resolve()
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
RAW_DATASET_PATH = PROJECT_ROOT / "data" / "raw" / "sage_articles_extraits.csv"
VECTOR_INDEX_PATH = PROJECT_ROOT / "data" / "vector_store" / "chroma"
VECTOR_MANIFEST_PATH = PROJECT_ROOT / "data" / "vector_store" / "index_manifest.json"
LOGGER = logging.getLogger(__name__)


def as_bool(value: object) -> bool:
    """Convertit les booléens Airflow, JSON et chaînes d'environnement."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def pipeline_environment(params: dict[str, object]) -> dict[str, object]:
    return {
        "SAGE_START_PAGE": params["start_page"],
        "SAGE_END_PAGE": params["end_page"],
        "SAGE_REQUEST_DELAY": params["request_delay"],
        "SCRAPING_HEADLESS": as_bool(params["headless"]),
        "SKIP_SCRAPING": as_bool(params["skip_scraping"]),
        "SKIP_INDEXING": as_bool(params["skip_indexing"]),
        "SKIP_POSTGRES": as_bool(params["skip_postgres"]),
        "SAGE_EMBEDDING_MODEL": params["embedding_model"],
        "SAGE_EMBEDDING_BATCH_SIZE": params["embedding_batch_size"],
        "SAGE_CHROMA_COLLECTION": params["chroma_collection"],
    }


def run_project_script(relative_path: str, arguments: list[str] | None = None) -> None:
    """Exécute un script existant sans capturer ses logs."""
    script_path = PROJECT_ROOT / relative_path
    if not script_path.is_file():
        raise FileNotFoundError(f"Script du pipeline absent: {script_path}")
    environment = os.environ.copy()
    environment["SAGE_PROJECT_ROOT"] = str(PROJECT_ROOT)
    environment["PYTHONPATH"] = str(PROJECT_ROOT)
    for name, value in pipeline_environment(get_current_context()["params"]).items():
        environment[name] = "true" if value is True else "false" if value is False else str(value)
    LOGGER.info("Début du script %s", relative_path)
    LOGGER.info("Racine projet: %s", PROJECT_ROOT)
    command = [sys.executable, str(script_path), *(arguments or [])]
    LOGGER.info("Commande: %s", " ".join(command))
    subprocess.run(command, cwd=PROJECT_ROOT, env=environment, check=True)
    LOGGER.info("Fin du script %s: succès", relative_path)


def require_internal_sagecare_database_url() -> None:
    """Refuse une URL hôte locale dans les tâches exécutées par Docker."""
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url:
        raise RuntimeError("DATABASE_URL est absente de l'environnement Airflow.")
    parsed = urlsplit(database_url)
    if parsed.scheme != "postgresql+psycopg" or parsed.hostname != "sagecare-postgres":
        raise RuntimeError(
            "DATABASE_URL Airflow doit utiliser postgresql+psycopg:// et "
            "l'hôte Docker sagecare-postgres:5432."
        )


def require_non_empty_file(path: Path, producer: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(
            f"{producer} s'est terminé sans créer le fichier attendu : {path}"
        )
    if path.stat().st_size == 0:
        raise RuntimeError(f"Le fichier créé est vide : {path}")


@task(task_id="collect_and_scrape", retries=2, retry_delay=timedelta(minutes=2), execution_timeout=timedelta(hours=3))
def collect_and_scrape_task() -> dict[str, str]:
    params = get_current_context()["params"]
    LOGGER.info("Paramètres scraping: pages=%s..%s, délai=%s, headless=%s, skip=%s",
                params["start_page"], params["end_page"], params["request_delay"],
                as_bool(params["headless"]), as_bool(params["skip_scraping"]))
    if as_bool(params["skip_scraping"]):
        require_non_empty_file(RAW_DATASET_PATH, "Le mode skip_scraping")
        LOGGER.info("Scraping ignoré : utilisation du dataset brut existant (%s).", RAW_DATASET_PATH)
        return {"status": "skipped_by_configuration", "dataset": str(RAW_DATASET_PATH)}
    run_project_script("services/knowledge_pipeline/scraping/scrape_sage_kb.py")
    require_non_empty_file(RAW_DATASET_PATH, "Le scraper")
    return {"status": "completed", "dataset": str(RAW_DATASET_PATH)}


@task(task_id="validate_raw_data", retries=0)
def validate_raw_data_task() -> None:
    run_project_script("services/knowledge_pipeline/validation/validate_raw_data.py")


@task(task_id="preprocess_data", retries=0)
def preprocess_data_task() -> None:
    run_project_script("services/knowledge_pipeline/preprocessing/preprocess_sage_kb.py")


@task(task_id="validate_final_dataset", retries=0)
def validate_final_dataset_task() -> None:
    run_project_script("services/knowledge_pipeline/validation/validate_final_dataset.py")


@task.branch(task_id="route_postgres", retries=0)
def route_postgres_task() -> str:
    if as_bool(get_current_context()["params"]["skip_postgres"]):
        LOGGER.info("PostgreSQL ignoré par configuration; poursuite vers le chunking.")
        return "chunk_articles"
    return "import_sage_articles_to_postgres"


@task(task_id="import_sage_articles_to_postgres", retries=0)
def import_sage_articles_to_postgres_task() -> None:
    require_internal_sagecare_database_url()
    run_project_script("database/scripts/check_connection.py")
    run_project_script("database/scripts/import_sage_articles.py")


@task(task_id="verify_sage_articles", retries=0)
def verify_sage_articles_task() -> None:
    require_internal_sagecare_database_url()
    run_project_script("database/scripts/verify_sage_articles.py")


@task(task_id="chunk_articles", retries=0, trigger_rule="none_failed_min_one_success")
def chunk_articles_task() -> None:
    run_project_script("services/knowledge_pipeline/chunking/chunk_sage_articles.py")


@task(task_id="validate_chunks", retries=0)
def validate_chunks_task() -> None:
    run_project_script("services/knowledge_pipeline/validation/validate_chunks.py")


@task(task_id="build_vector_index", retries=0, execution_timeout=timedelta(hours=2))
def build_vector_index_task() -> dict[str, str]:
    if as_bool(get_current_context()["params"]["skip_indexing"]):
        if not VECTOR_INDEX_PATH.is_dir() or not VECTOR_MANIFEST_PATH.is_file():
            raise FileNotFoundError(
                "skip_indexing=true mais aucun index Chroma complet n'est disponible: "
                f"{VECTOR_INDEX_PATH}, {VECTOR_MANIFEST_PATH}"
            )
        LOGGER.info("Indexation ignorée : validation de l'index existant (%s).", VECTOR_INDEX_PATH)
        return {"status": "existing_index_reused", "index": str(VECTOR_INDEX_PATH)}
    run_project_script("services/knowledge_pipeline/embeddings/build_vector_index.py")
    return {"status": "rebuilt", "index": str(VECTOR_INDEX_PATH)}


@task(task_id="validate_vector_index", retries=0)
def validate_vector_index_task() -> None:
    run_project_script("services/knowledge_pipeline/validation/validate_vector_index.py")


@task(task_id="archive_dataset", retries=0)
def archive_dataset_task() -> None:
    command = (
        "from services.knowledge_pipeline.pipeline.run_pipeline import archive_final_dataset; "
        "paths=archive_final_dataset(); "
        "[print(f'Archive créée: {path}', flush=True) for path in paths]"
    )
    subprocess.run([sys.executable, "-c", command], cwd=PROJECT_ROOT, env=os.environ.copy(), check=True)


with DAG(
    dag_id="sage_kb_pipeline",
    description="Construit et valide le dataset Sage RAG, le synchronise dans PostgreSQL, l'indexe dans Chroma et l'archive.",
    schedule=None,
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    tags=["sage", "scraping", "rag", "dataset"],
    params={
        "start_page": Param(1, type="integer", minimum=1, description="Première page Sage."),
        "end_page": Param(1, type="integer", minimum=1, description="Dernière page Sage."),
        "request_delay": Param(2, type="number", minimum=0, description="Délai entre pages en secondes."),
        "headless": Param(True, type="boolean", description="Exécute Chrome sans interface."),
        "skip_scraping": Param(True, type="boolean", description="Réutilise le CSV brut existant."),
        "skip_indexing": Param(False, type="boolean", description="Réutilise l'index existant puis le valide."),
        "skip_postgres": Param(False, type="boolean", description="Ignore l'import et la vérification PostgreSQL."),
        "embedding_model": Param(DEFAULT_EMBEDDING_MODEL, type="string", minLength=1, description="Modèle Sentence Transformers."),
        "embedding_batch_size": Param(32, type="integer", minimum=1, description="Taille des batches."),
        "chroma_collection": Param("sage_kb_chunks", type="string", minLength=1, description="Collection Chroma."),
    },
) as dag:
    collect_and_scrape = collect_and_scrape_task()
    validate_raw_data = validate_raw_data_task()
    preprocess_data = preprocess_data_task()
    validate_final_dataset = validate_final_dataset_task()
    route_postgres = route_postgres_task()
    import_sage_articles_to_postgres = import_sage_articles_to_postgres_task()
    verify_sage_articles = verify_sage_articles_task()
    chunk_articles = chunk_articles_task()
    validate_chunks = validate_chunks_task()
    build_vector_index = build_vector_index_task()
    validate_vector_index = validate_vector_index_task()
    archive_dataset = archive_dataset_task()

    collect_and_scrape >> validate_raw_data >> preprocess_data >> validate_final_dataset >> route_postgres
    route_postgres >> import_sage_articles_to_postgres >> verify_sage_articles >> chunk_articles
    route_postgres >> chunk_articles
    chunk_articles >> validate_chunks >> build_vector_index >> validate_vector_index >> archive_dataset
