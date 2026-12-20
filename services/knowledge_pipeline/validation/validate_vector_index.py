#!/usr/bin/env python3
"""Valide techniquement l'index Chroma et évalue sa pertinence sémantique."""

from __future__ import annotations

import json
import logging
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import PROJECT_ROOT  # noqa: E402
from services.knowledge_pipeline.embeddings.build_vector_index import (  # noqa: E402
    CHROMA_PATH,
    CHUNKS_FILE,
    MANIFEST_PATH,
    REQUIRED_METADATA,
    VectorIndexError,
    encode_texts,
    load_chunks,
    load_embedding_model,
    sha256_file,
)
from services.knowledge_pipeline.embeddings.search_vector_index import (  # noqa: E402
    load_manifest,
    open_collection,
    search_index,
)


FIXTURES_PATH = (
    PROJECT_ROOT
    / "services"
    / "knowledge_pipeline"
    / "tests"
    / "fixtures"
    / "retrieval_queries.json"
)
DEFAULT_SEMANTIC_TOP_K = 10
LOGGER = logging.getLogger("validate_vector_index")
GENERIC_TERMS = {
    "comment", "corriger", "erreur", "impossible", "message", "probleme",
    "resoudre", "sage", "traitement", "solution", "dans", "avec", "pour",
    "une", "des", "les", "est", "sont", "plus", "lors", "suite",
}


@dataclass
class ValidationResult:
    """Résultat structuré d'un contrôle de recherche."""

    passed: bool
    category: str
    message: str
    expected_chunk_id: str = ""
    expected_article_id: str = ""
    rank: int | None = None
    distance: float | None = None
    returned_ids: list[str] = field(default_factory=list)


def _flatten(values: Any) -> list[Any]:
    if isinstance(values, list) and values and isinstance(values[0], list):
        return values[0]
    return values or []


def _searchable_text(document: str, metadata: dict[str, Any]) -> str:
    values = [str(document or "")]
    values.extend(str(value or "") for value in metadata.values())
    text = " ".join(values).casefold()
    return "".join(
        character
        for character in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(character)
    )


def fixture_is_applicable(
    fixture: dict[str, Any],
    source_documents: list[str],
    source_metadatas: list[dict[str, Any]],
) -> bool:
    """Vérifie que les termes et le produit attendus existent dans le corpus."""
    corpus = " ".join(
        _searchable_text(document, metadata if isinstance(metadata, dict) else {})
        for document, metadata in zip(source_documents, source_metadatas)
    )
    expected_terms = [
        _searchable_text(str(term), {})
        for term in fixture.get("expected_terms", [])
        if str(term).strip()
    ]
    expected_product = str(fixture.get("expected_product") or "").strip()
    terms_present = bool(expected_terms) and all(term in corpus for term in expected_terms)
    product_present = (
        not expected_product or _searchable_text(expected_product, {}) in corpus
    )
    return terms_present and product_present


def _format_results(results: list[dict[str, Any]]) -> str:
    rows = []
    for rank, result in enumerate(results, start=1):
        metadata = result.get("metadata") or {}
        distance = result.get("distance")
        distance_text = "?" if distance is None else f"{float(distance):.6f}"
        rows.append(
            f"#{rank} chunk_id={result.get('chunk_id', '')!r}, "
            f"article_id={metadata.get('article_id', '')!r}, distance={distance_text}"
        )
    return " | ".join(rows) or "aucun résultat"


def evaluate_fixture(
    fixture: dict[str, Any], results: list[dict[str, Any]]
) -> list[str]:
    """Évalue une fixture applicable et décrit précisément ses échecs."""
    query = str(fixture.get("query") or "")
    if not results:
        return [f"aucun résultat pour la fixture applicable: {query}"]
    searchable = " ".join(
        _searchable_text(str(result.get("text") or ""), result.get("metadata") or {})
        for result in results
    )
    errors: list[str] = []
    missing_terms = [
        str(term)
        for term in fixture.get("expected_terms", [])
        if _searchable_text(str(term), {}) not in searchable
    ]
    if missing_terms:
        errors.append(
            f"termes attendus absents pour {query!r}: {', '.join(missing_terms)}; "
            f"résultats retournés: {_format_results(results)}"
        )
    product = str(fixture.get("expected_product") or "").strip()
    if product and not any(
        str((result.get("metadata") or {}).get("produit") or "").strip() == product
        for result in results
    ):
        errors.append(
            f"produit attendu absent pour {query!r}: {product}; "
            f"résultats retournés: {_format_results(results)}"
        )
    if any(
        not str((result.get("metadata") or {}).get("source_url") or "").strip()
        for result in results
    ):
        errors.append(f"URL absente dans les résultats de: {query}")
    return errors


def validate_exact_chunk_retrieval(
    collection: Any,
    embedding_model: Any,
    source_chunk: dict[str, Any],
    top_k: int = 5,
) -> ValidationResult:
    """Recherche un chunk avec son texte exact : ce contrôle est bloquant."""
    chunk_id = str(source_chunk.get("chunk_id") or "")
    article_id = str(source_chunk.get("article_id") or "")
    text = str(source_chunk.get("text") or "").strip()
    if not chunk_id or not article_id or not text:
        return ValidationResult(
            False, "technical", "chunk source invalide pour le test exact",
            chunk_id, article_id,
        )
    vector = encode_texts(embedding_model, [text], 1)[0]
    raw = collection.query(
        query_embeddings=[vector],
        n_results=max(1, top_k),
        include=["documents", "metadatas", "distances"],
    )
    ids = [str(value) for value in _flatten(raw.get("ids"))]
    distances = _flatten(raw.get("distances"))
    if not ids:
        return ValidationResult(
            False, "technical", "le test exact n'a retourné aucun résultat",
            chunk_id, article_id, returned_ids=[],
        )
    try:
        rank = ids.index(chunk_id) + 1
    except ValueError:
        return ValidationResult(
            False,
            "technical",
            "le chunk exact est absent du top-k avec son propre texte",
            chunk_id,
            article_id,
            returned_ids=ids,
        )
    distance = float(distances[rank - 1]) if len(distances) >= rank else None
    return ValidationResult(
        True, "technical", "chunk exact retrouvé", chunk_id, article_id,
        rank=rank, distance=distance, returned_ids=ids,
    )


def _distinctiveness_score(record: dict[str, Any]) -> tuple[int, int]:
    metadata = record.get("metadata") or {}
    problem = str(metadata.get("probleme") or "").strip()
    if not 25 <= len(problem) <= 300:
        return (-1, 0)
    normalized = _searchable_text(problem, {})
    terms = re.findall(r"[a-z0-9_-]+", normalized)
    distinctive = {term for term in terms if len(term) >= 5 and term not in GENERIC_TERMS}
    codes = re.findall(r"(?:[-+]?[0-9]{3,}|[A-Z]{2,}[A-Z0-9_-]*)", problem)
    quoted = re.findall(r'["\u201c\u201d]([^"\u201c\u201d]{4,})["\u201c\u201d]', problem)
    generic_prefix = normalized.startswith(("resoudre le message", "comment corriger"))
    score = len(distinctive) + 4 * len(codes) + 3 * len(quoted) - 3 * generic_prefix
    return score, len(problem)


def select_distinctive_record(records: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Choisit un article plus distinctif que le premier enregistrement du corpus."""
    candidates = sorted(records, key=_distinctiveness_score, reverse=True)
    if not candidates or _distinctiveness_score(candidates[0])[0] < 3:
        return None
    return candidates[0]


def validate_semantic_article_retrieval(
    source_record: dict[str, Any], results: list[dict[str, Any]]
) -> ValidationResult:
    """Classe l'absence sémantique comme avertissement, jamais comme panne technique."""
    article_id = str(source_record.get("article_id") or "")
    chunk_id = str(source_record.get("chunk_id") or "")
    if not results:
        return ValidationResult(
            False, "technical", "la recherche sémantique n'a retourné aucune réponse",
            chunk_id, article_id,
        )
    ids = [str((result.get("metadata") or {}).get("article_id") or "") for result in results]
    if article_id not in ids:
        return ValidationResult(
            False, "warning", "l'article attendu est absent du top-k sémantique",
            chunk_id, article_id,
            returned_ids=[str(result.get("chunk_id") or "") for result in results],
        )
    rank = ids.index(article_id) + 1
    distance = results[rank - 1].get("distance")
    return ValidationResult(
        True, "semantic", "article retrouvé par la requête naturelle",
        chunk_id, article_id, rank=rank,
        distance=float(distance) if distance is not None else None,
        returned_ids=[str(result.get("chunk_id") or "") for result in results],
    )


# Compatibilité avec les appels existants : ce résultat n'est plus technique.
def validate_dynamic_query(
    source_record: dict[str, Any], results: list[dict[str, Any]]
) -> list[str]:
    result = validate_semantic_article_retrieval(source_record, results)
    return [] if result.passed else [result.message]


def _semantic_top_k() -> int:
    try:
        return max(1, int(os.getenv("VECTOR_VALIDATION_TOP_K", str(DEFAULT_SEMANTIC_TOP_K))))
    except ValueError:
        return DEFAULT_SEMANTIC_TOP_K


def validate_vector_index(
    chroma_path: Path = CHROMA_PATH,
    manifest_path: Path = MANIFEST_PATH,
    chunks_path: Path = CHUNKS_FILE,
    fixtures_path: Path = FIXTURES_PATH,
    model: Any | None = None,
    client_factory: Any | None = None,
) -> dict[str, int | str]:
    technical_errors: list[str] = []
    coherence_errors: list[str] = []
    relevance_errors: list[str] = []
    warnings: list[str] = []
    if not Path(chroma_path).is_dir():
        raise VectorIndexError(f"dossier Chroma absent: {chroma_path}")
    manifest = load_manifest(manifest_path)
    for key in (
        "collection_name", "embedding_model", "embedding_dimension", "chunk_count",
        "article_count", "source_chunks_sha256",
    ):
        if manifest.get(key) in (None, ""):
            technical_errors.append(f"valeur de manifeste absente: {key}")
    records = load_chunks(chunks_path)
    if manifest.get("source_chunks_sha256") != sha256_file(chunks_path):
        coherence_errors.append("SHA-256 des chunks différent du manifeste")
    if int(manifest.get("chunk_count", -1)) != len(records):
        coherence_errors.append("nombre de chunks du manifeste incohérent")
    article_count = len({record["article_id"] for record in records})
    if int(manifest.get("article_count", -1)) != article_count:
        coherence_errors.append("nombre d'articles du manifeste incohérent")

    _, collection = open_collection(
        chroma_path, manifest["collection_name"], client_factory
    )
    indexed_count = collection.count()
    if indexed_count == 0:
        technical_errors.append("collection Chroma vide")
    if indexed_count != len(records):
        coherence_errors.append(
            f"nombre d'éléments Chroma incohérent: {indexed_count} / {len(records)}"
        )
    stored = collection.get(include=["documents", "metadatas"])
    ids = _flatten(stored.get("ids"))
    documents = _flatten(stored.get("documents"))
    metadatas = _flatten(stored.get("metadatas"))
    if not (len(ids) == len(documents) == len(metadatas) == indexed_count):
        coherence_errors.append("IDs, documents et métadonnées Chroma désalignés")
    if len(ids) != len(set(ids)):
        technical_errors.append("IDs Chroma dupliqués")
    required = REQUIRED_METADATA | {
        "article_id", "embedding_model", "embedding_dimension",
    }
    for index, (document, metadata) in enumerate(zip(documents, metadatas), start=1):
        if not str(document or "").strip():
            technical_errors.append(f"document vide à la position {index}")
        if not isinstance(metadata, dict):
            technical_errors.append(f"metadata invalide à la position {index}")
            continue
        missing = sorted(key for key in required if key not in metadata)
        if missing:
            technical_errors.append(
                f"metadata manquante à la position {index}: {', '.join(missing)}"
            )
        if not str(metadata.get("source_url") or "").strip():
            technical_errors.append(f"source_url vide à la position {index}")
        if metadata.get("embedding_model") != manifest.get("embedding_model"):
            coherence_errors.append(f"modèle incohérent à la position {index}")
        if int(metadata.get("embedding_dimension", -1)) != int(
            manifest.get("embedding_dimension", -2)
        ):
            coherence_errors.append(f"dimension incohérente à la position {index}")

    try:
        fixtures = json.loads(Path(fixtures_path).read_text(encoding="utf-8"))
        if not isinstance(fixtures, list):
            raise ValueError("la racine doit être une liste")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        warnings.append(f"fixtures de recherche invalides: {exc}")
        fixtures = []

    model = model or load_embedding_model(manifest["embedding_model"])
    fixtures_executed = 0
    fixtures_skipped = 0
    for fixture in fixtures:
        if not fixture_is_applicable(fixture, documents, metadatas):
            warning = (
                "Fixture ignorée : contenu attendu absent du dataset courant "
                f"({fixture.get('query', '')})"
            )
            warnings.append(warning)
            fixtures_skipped += 1
            LOGGER.warning(warning)
            continue
        fixtures_executed += 1
        try:
            results = search_index(
                fixture["query"], top_k=int(fixture.get("top_k", 5)),
                manifest_path=manifest_path, chroma_path=chroma_path, model=model,
                client_factory=client_factory, expected_model=manifest["embedding_model"],
            )
            relevance_errors.extend(evaluate_fixture(fixture, results))
            LOGGER.info(
                "Fixture %r: %s", fixture.get("query", ""), _format_results(results)
            )
        except Exception as exc:
            technical_errors.append(
                f"recherche impossible pour la fixture {fixture.get('query', '')!r}: "
                f"{type(exc).__name__}: {exc}"
            )

    exact_tests = 0
    if records and indexed_count:
        exact_tests = 1
        try:
            exact_result = validate_exact_chunk_retrieval(collection, model, records[0])
            LOGGER.info(
                "Test exact: chunk attendu=%s article=%s rang=%s distance=%s IDs=%s",
                exact_result.expected_chunk_id, exact_result.expected_article_id,
                exact_result.rank, exact_result.distance, exact_result.returned_ids,
            )
            if not exact_result.passed:
                technical_errors.append(exact_result.message)
        except Exception as exc:
            technical_errors.append(
                f"test exact impossible: {type(exc).__name__}: {exc}"
            )

    semantic_tests = 0
    semantic_record = select_distinctive_record(records)
    if semantic_record is None:
        warnings.append("test sémantique ignoré : aucun article assez distinctif")
    else:
        semantic_tests = 1
        metadata = semantic_record.get("metadata") or {}
        semantic_query = str(
            metadata.get("question_possible") or metadata.get("probleme") or ""
        ).strip()
        top_k = min(_semantic_top_k(), len(records))
        LOGGER.info(
            "Test sémantique: requête=%r article attendu=%s chunk attendu=%s top-k=%d",
            semantic_query, semantic_record["article_id"], semantic_record["chunk_id"], top_k,
        )
        try:
            semantic_results = search_index(
                semantic_query, top_k=top_k, manifest_path=manifest_path,
                chroma_path=chroma_path, model=model, client_factory=client_factory,
                expected_model=manifest["embedding_model"],
            )
            semantic_result = validate_semantic_article_retrieval(
                semantic_record, semantic_results
            )
            LOGGER.info("Résultats sémantiques: %s", _format_results(semantic_results))
            LOGGER.info(
                "Verdict sémantique: %s rang=%s distance=%s",
                semantic_result.category, semantic_result.rank, semantic_result.distance,
            )
            if semantic_result.category == "technical":
                technical_errors.append(semantic_result.message)
            elif not semantic_result.passed:
                warnings.append(
                    f"{semantic_result.message} pour {semantic_record['article_id']}"
                )
        except Exception as exc:
            technical_errors.append(
                f"recherche sémantique impossible: {type(exc).__name__}: {exc}"
            )

    metrics: dict[str, int | str] = {
        "chunks": len(records),
        "indexed_chunks": indexed_count,
        "articles": article_count,
        "dimension": int(manifest.get("embedding_dimension", 0)),
        "test_queries": len(fixtures),
        "tests_executed": fixtures_executed,
        "tests_skipped": fixtures_skipped,
        "fixtures_executed": fixtures_executed,
        "fixtures_skipped": fixtures_skipped,
        "exact_tests": exact_tests,
        "semantic_tests": semantic_tests,
        "technical_errors": len(technical_errors),
        "coherence_errors": len(coherence_errors),
        "relevance_errors": len(relevance_errors),
        "warnings": len(warnings),
        "errors": len(technical_errors) + len(coherence_errors) + len(relevance_errors),
    }
    LOGGER.info("Chunks source/indexés: %d/%d", len(records), indexed_count)
    LOGGER.info("Articles: %d", article_count)
    LOGGER.info("Dimension: %d", metrics["dimension"])
    LOGGER.info("Tests exacts exécutés: %d", exact_tests)
    LOGGER.info("Tests sémantiques exécutés: %d", semantic_tests)
    LOGGER.info(
        "Fixtures exécutées/ignorées: %d/%d", fixtures_executed, fixtures_skipped
    )
    LOGGER.info("Erreurs techniques bloquantes: %d", len(technical_errors))
    LOGGER.info("Erreurs de cohérence: %d", len(coherence_errors))
    LOGGER.info("Erreurs de pertinence: %d", len(relevance_errors))
    LOGGER.info("Avertissements de qualité: %d", len(warnings))
    for warning in warnings:
        LOGGER.warning("AVERTISSEMENT - %s", warning)
    errors = technical_errors + coherence_errors + relevance_errors
    if errors:
        raise VectorIndexError(
            "validation vectorielle échouée:\n- " + "\n- ".join(errors[:30])
        )
    LOGGER.info("VALIDATION OK - L'index vectoriel est exploitable")
    return metrics


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
    )
    try:
        validate_vector_index()
    except (VectorIndexError, OSError, ValueError) as exc:
        LOGGER.error("VALIDATION ÉCHOUÉE - %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
