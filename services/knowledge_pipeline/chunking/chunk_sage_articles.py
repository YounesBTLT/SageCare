#!/usr/bin/env python3
"""Découpage sémantique déterministe du dataset RAG Sage."""

from __future__ import annotations

import csv
import json
import logging
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import CHUNKS_CSV_FILE, CHUNKS_JSONL_FILE, RAG_DATASET_FILE  # noqa: E402

INPUT_FILE = RAG_DATASET_FILE
OUTPUT_JSONL = CHUNKS_JSONL_FILE
OUTPUT_CSV = CHUNKS_CSV_FILE

MAX_CHUNK_CHARS = 1800
MIN_CHUNK_CHARS = 200
CHUNK_OVERLAP_CHARS = 200

CSV_COLUMNS = [
    "chunk_id",
    "article_id",
    "chunk_index",
    "total_chunks",
    "section",
    "probleme",
    "produit",
    "type_document",
    "mots_cles",
    "source_url",
    "text",
    "char_count",
]

SECTION_LABELS = {
    "probleme": "Problème",
    "cause_probable": "Cause probable",
    "solution": "Solution",
    "etapes_resolution": "Étapes de résolution",
    "contenu_general": "Contenu",
}

HEADING_TO_SECTION = {
    "probleme": "probleme",
    "cause probable": "cause_probable",
    "solution": "solution",
    "etapes de resolution": "etapes_resolution",
    "informations rag": "informations_rag",
}

LOGGER = logging.getLogger("chunking_sage")


def normalize_text_for_chunking(value: object) -> str:
    """Normalise les espaces sans altérer accents, ponctuation ou chemins."""
    if value is None:
        return ""
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\ufeff", " ").replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    normalized: list[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if normalized and not previous_blank:
                normalized.append("")
            previous_blank = True
            continue
        normalized.append(line)
        previous_blank = False
    return "\n".join(normalized).strip()


def _heading_key(value: str) -> str:
    import unicodedata

    text = unicodedata.normalize("NFKD", value)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"\s+", " ", text).strip().lower().strip(" :.-")


def parse_rag_sections(text: str) -> dict[str, str]:
    """Extrait les sections métier du Markdown produit par le preprocessing."""
    sections: dict[str, list[str]] = {}
    current_section: str | None = None

    for line in normalize_text_for_chunking(text).split("\n"):
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current_section = HEADING_TO_SECTION.get(_heading_key(heading.group(1)))
            if current_section and current_section != "informations_rag":
                sections.setdefault(current_section, [])
            continue
        if line.startswith("# ") or not current_section or current_section == "informations_rag":
            continue
        sections[current_section].append(line)

    return {
        name: normalize_text_for_chunking("\n".join(lines))
        for name, lines in sections.items()
        if normalize_text_for_chunking("\n".join(lines))
    }


def split_paragraphs(text: str) -> list[str]:
    """Découpe en unités cohérentes tout en gardant chaque étape intacte."""
    normalized = normalize_text_for_chunking(text)
    if not normalized:
        return []

    paragraphs: list[str] = []
    buffer: list[str] = []
    for line in normalized.split("\n"):
        stripped = line.strip()
        is_list_item = bool(
            re.match(r"^(?:[-•]|(?:étape\s+)?\d+\s*[\).:\-])\s*", stripped, re.IGNORECASE)
        )
        if not stripped:
            if buffer:
                paragraphs.append("\n".join(buffer))
                buffer = []
        elif is_list_item:
            if buffer:
                paragraphs.append("\n".join(buffer))
                buffer = []
            paragraphs.append(stripped)
        else:
            buffer.append(stripped)
    if buffer:
        paragraphs.append("\n".join(buffer))
    return paragraphs


def split_sentences(text: str) -> list[str]:
    """Découpe prudemment un paragraphe en phrases."""
    normalized = re.sub(r"\s+", " ", normalize_text_for_chunking(text)).strip()
    if not normalized:
        return []
    return [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ0-9])",
            normalized,
        )
        if sentence.strip()
    ]


def _split_oversized_unit(text: str, max_chars: int) -> list[str]:
    sentences = split_sentences(text)
    if len(sentences) > 1:
        return _pack_units(sentences, max_chars)

    words = text.split()
    pieces: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join(current + [word])
        if current and len(candidate) > max_chars:
            pieces.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        pieces.append(" ".join(current))
    return pieces


def _pack_units(units: list[str], max_chars: int) -> list[str]:
    expanded: list[str] = []
    for unit in units:
        if len(unit) <= max_chars:
            expanded.append(unit)
        else:
            expanded.extend(_split_oversized_unit(unit, max_chars))

    pieces: list[str] = []
    current = ""
    for unit in expanded:
        candidate = unit if not current else f"{current}\n\n{unit}"
        if current and len(candidate) > max_chars:
            pieces.append(current)
            current = unit
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def _overlap_tail(text: str, overlap_chars: int) -> str:
    if overlap_chars <= 0:
        return ""
    sentences = split_sentences(text)
    tail: list[str] = []
    for sentence in reversed(sentences):
        candidate = " ".join([sentence] + tail)
        if tail and len(candidate) > overlap_chars:
            break
        if len(candidate) <= overlap_chars:
            tail.insert(0, sentence)
    if tail:
        return " ".join(tail)
    raw_tail = text[-overlap_chars:]
    return raw_tail.split(" ", 1)[-1].strip()


def split_long_section(
    text: str,
    max_chars: int = MAX_CHUNK_CHARS,
    overlap_chars: int = CHUNK_OVERLAP_CHARS,
) -> list[str]:
    """Découpe une section longue sans chevauchement entre sections différentes."""
    normalized = normalize_text_for_chunking(text)
    if not normalized:
        return []
    if len(normalized) <= max_chars:
        return [normalized]

    target_chars = max(100, max_chars - max(0, overlap_chars))
    pieces = _pack_units(split_paragraphs(normalized), target_chars)

    if len(pieces) >= 2 and len(pieces[-1]) < MIN_CHUNK_CHARS:
        merged = f"{pieces[-2]}\n\n{pieces[-1]}"
        if len(merged) <= target_chars:
            pieces[-2:] = [merged]

    with_overlap = [pieces[0]]
    for previous, current in zip(pieces, pieces[1:]):
        overlap = _overlap_tail(previous, overlap_chars)
        candidate = f"{overlap}\n\n{current}" if overlap else current
        with_overlap.append(candidate[:max_chars].rstrip())
    return with_overlap


def build_chunk_text(
    probleme: str,
    produit: str,
    section_name: str,
    section_content: str,
) -> str:
    """Ajoute le contexte minimal nécessaire à la compréhension autonome."""
    context = [f"Problème : {normalize_text_for_chunking(probleme)}"]
    if normalize_text_for_chunking(produit):
        context.append(f"Produit : {normalize_text_for_chunking(produit)}")
    label = SECTION_LABELS.get(section_name, "Contenu")
    content = normalize_text_for_chunking(section_content)
    return "\n".join(context) + f"\n\n{label} :\n{content}".rstrip()


def _fallback_sections(row: dict[str, str]) -> dict[str, str]:
    return {
        name: value
        for name, value in {
            "probleme": normalize_text_for_chunking(row.get("probleme", "")),
            "cause_probable": normalize_text_for_chunking(row.get("cause_probable", "")),
            "solution": normalize_text_for_chunking(row.get("solution", "")),
            "etapes_resolution": normalize_text_for_chunking(row.get("etapes_resolution", "")),
        }.items()
        if value
    }


def create_article_chunks(row: dict[str, str]) -> list[dict[str, Any]]:
    """Transforme un article en chunks ordonnés et déterministes."""
    article_id = normalize_text_for_chunking(row.get("id", ""))
    probleme = normalize_text_for_chunking(row.get("probleme", ""))
    produit = normalize_text_for_chunking(row.get("produit", "")) or "Sage / ERP"
    sections = parse_rag_sections(row.get("texte_rag", ""))
    fallback = _fallback_sections(row)
    for name, value in fallback.items():
        sections.setdefault(name, value)

    cause = sections.get("cause_probable", "")
    solution = sections.get("solution", "")
    steps = sections.get("etapes_resolution", "")
    if solution and steps and normalize_text_for_chunking(solution) == normalize_text_for_chunking(steps):
        steps = ""

    section_payloads: list[tuple[str, str]] = []
    if cause and len(cause) >= MIN_CHUNK_CHARS:
        section_payloads.append(("cause_probable", cause))
    elif cause:
        if solution:
            solution = f"Cause probable :\n{cause}\n\nSolution :\n{solution}"
        elif steps:
            steps = f"Cause probable :\n{cause}\n\nÉtapes :\n{steps}"
        else:
            section_payloads.append(("cause_probable", cause))

    if solution:
        section_payloads.append(("solution", solution))
    if steps:
        section_payloads.append(("etapes_resolution", steps))

    if not section_payloads:
        general = normalize_text_for_chunking(row.get("texte_rag", "")) or probleme
        if general:
            section_payloads.append(("contenu_general", general))

    draft_chunks: list[dict[str, Any]] = []
    for section_name, content in section_payloads:
        empty_shell = build_chunk_text(probleme, produit, section_name, "")
        content_budget = max(200, MAX_CHUNK_CHARS - len(empty_shell) - 2)
        parts = split_long_section(content, content_budget, CHUNK_OVERLAP_CHARS)
        for part in parts:
            text = build_chunk_text(probleme, produit, section_name, part)
            draft_chunks.append({"section": section_name, "text": text})

    total_chunks = len(draft_chunks)
    records: list[dict[str, Any]] = []
    for chunk_index, draft in enumerate(draft_chunks, start=1):
        records.append(
            {
                "chunk_id": f"{article_id}_chunk_{chunk_index:03d}",
                "article_id": article_id,
                "text": draft["text"],
                "metadata": {
                    "probleme": probleme,
                    "produit": produit,
                    "section": draft["section"],
                    "chunk_index": chunk_index,
                    "total_chunks": total_chunks,
                    "type_document": normalize_text_for_chunking(row.get("type_document", "")),
                    "mots_cles": normalize_text_for_chunking(row.get("mots_cles", "")),
                    "source_url": normalize_text_for_chunking(row.get("source_url", "")),
                    "question_possible": normalize_text_for_chunking(row.get("question_possible", "")),
                },
            }
        )
    return records


def load_articles(path: Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return [{key: value or "" for key, value in row.items()} for row in reader]


def write_jsonl_atomic(path: Path, records: list[dict[str, Any]]) -> None:
    final_path = Path(path)
    final_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = final_path.with_suffix(final_path.suffix + ".tmp")
    try:
        with temporary_path.open("w", encoding="utf-8", newline="\n") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        os.replace(temporary_path, final_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _flatten_record(record: dict[str, Any]) -> dict[str, Any]:
    metadata = record["metadata"]
    return {
        "chunk_id": record["chunk_id"],
        "article_id": record["article_id"],
        "chunk_index": metadata["chunk_index"],
        "total_chunks": metadata["total_chunks"],
        "section": metadata["section"],
        "probleme": metadata["probleme"],
        "produit": metadata["produit"],
        "type_document": metadata["type_document"],
        "mots_cles": metadata["mots_cles"],
        "source_url": metadata["source_url"],
        "text": record["text"],
        "char_count": len(record["text"]),
    }


def write_csv_atomic(path: Path, records: list[dict[str, Any]]) -> None:
    final_path = Path(path)
    final_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = final_path.with_suffix(final_path.suffix + ".tmp")
    try:
        with temporary_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(_flatten_record(record) for record in records)
        os.replace(temporary_path, final_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    articles = load_articles(INPUT_FILE)
    chunks = [chunk for article in articles for chunk in create_article_chunks(article)]
    write_jsonl_atomic(OUTPUT_JSONL, chunks)
    write_csv_atomic(OUTPUT_CSV, chunks)

    articles_with_chunks = len({chunk["article_id"] for chunk in chunks})
    sizes = [len(chunk["text"]) for chunk in chunks]
    sections = Counter(chunk["metadata"]["section"] for chunk in chunks)
    LOGGER.info("Articles chargés: %d", len(articles))
    LOGGER.info("Articles traités: %d", articles_with_chunks)
    LOGGER.info("Chunks générés: %d", len(chunks))
    LOGGER.info("Articles sans chunk: %d", len(articles) - articles_with_chunks)
    LOGGER.info(
        "Moyenne de chunks par article: %.2f",
        len(chunks) / len(articles) if articles else 0,
    )
    LOGGER.info("Taille moyenne: %.1f", sum(sizes) / len(sizes) if sizes else 0)
    LOGGER.info("Taille minimale: %d", min(sizes) if sizes else 0)
    LOGGER.info("Taille maximale: %d", max(sizes) if sizes else 0)
    LOGGER.info("Répartition par section: %s", dict(sorted(sections.items())))
    LOGGER.info("JSONL: %s", OUTPUT_JSONL)
    LOGGER.info("CSV de contrôle: %s", OUTPUT_CSV)


if __name__ == "__main__":
    main()
