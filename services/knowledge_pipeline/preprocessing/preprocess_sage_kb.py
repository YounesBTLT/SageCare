#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prétraitement d'articles Sage KnowledgeBase pour une base RAG.

Entrée attendue :
    sage_articles_extraits.csv

Sortie principale :
    sage_articles_rag.csv

Sortie de contrôle par défaut :
    sage_articles_rejected.csv
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import parse_qs, urlsplit, urlunsplit


# =========================
# Configuration
# =========================

_IMPORT_ROOT = Path(__file__).resolve().parents[3]
if str(_IMPORT_ROOT) not in sys.path:
    sys.path.insert(0, str(_IMPORT_ROOT))

from shared.python.paths import (  # noqa: E402
    PROCESSED_DATA_DIR, RAG_DATASET_FILE, RAW_ARTICLES_FILE, REJECTED_DATASET_FILE,
)

INPUT_FILE = RAW_ARTICLES_FILE
OUTPUT_CLEAN = PROCESSED_DATA_DIR / "sage_articles_clean.csv"
OUTPUT_RAG = RAG_DATASET_FILE
OUTPUT_REJECTED = REJECTED_DATASET_FILE
OUTPUT_JSONL = PROCESSED_DATA_DIR / "sage_articles_rag.jsonl"

GENERATE_CLEAN_FILE = False
GENERATE_JSONL = False


EXPECTED_COLUMNS = {
    "titre_liste",
    "titre_article",
    "url",
    "cause",
    "resolution",
    "contenu_complet",
}

RAG_COLUMNS = [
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
]

FORBIDDEN_ARTIFICIAL_TEXTS = {
    "cause non precisee dans l'article.",
    "non detaillees dans l'article.",
    "non precises.",
}

CAUSE_HEADERS = [
    "cause",
    "causes",
    "cause probable",
    "origine",
    "pourquoi",
    "explication",
]

SOLUTION_HEADERS = [
    "résolution",
    "resolution",
    "solution",
    "contournement",
    "correction",
    "comment résoudre",
    "comment resoudre",
]

PROCEDURE_HEADERS = [
    "procédure",
    "procedure",
    "étapes",
    "etapes",
]

ALL_SECTION_HEADERS = CAUSE_HEADERS + SOLUTION_HEADERS + PROCEDURE_HEADERS + [
    "problème",
    "probleme",
    "description",
    "la description",
    "résumé",
    "resume",
    "contexte",
    "produit",
    "s'applique à",
    "applies to",
]

NOISE_PATTERNS = [
    r"(?im)^\s*accueil\s*$",
    r"(?im)^\s*se connecter\s*$",
    r"(?im)^\s*ouvrir un ticket\s*$",
    r"(?im)^\s*articles associés\s*$",
    r"(?im)^\s*articles similaires\s*$",
    r"(?im)^\s*derni[eè]re mise [aà] jour.*$",
    r"(?im)^\s*cet article vous a-t-il [eé]t[eé] utile\s*\??\s*$",
    r"(?im)^\s*merci pour votre retour.*$",
    r"(?im)^\s*powered by.*$",
    r"(?im)^\s*sage knowledgebase\s*$",
]

STOP_MARKERS = [
    "est-ce que cela a aidé",
    "est-ce que cela a aide",
    "mots clés:",
    "mots cles:",
    "id de la solution:",
    "publié le:",
    "publie le:",
    "s'applique à:",
    "s'applique a:",
    "services et assistance",
    "espace client my sage",
    "sage university",
    "forums de la communauté",
    "forums de la communaute",
    "à propos de sage",
    "a propos de sage",
    "conseils pour la recherche",
    "voir toutes les faq",
    "france | français",
    "france | francais",
    "© sage",
    "informations légales",
    "informations legales",
    "protection de la vie privée",
    "protection de la vie privee",
    "rgpd",
    "plan du site",
]

ARTIFICIAL_TEXT_VALUES = FORBIDDEN_ARTIFICIAL_TEXTS

KEYWORD_PATTERNS = {
    "erreur": r"\b(erreur|message|impossible|echec|incident|anomalie)\b",
    "SQL": r"\b(sql|serveur sql|sql server|base de donnees|collation)\b",
    "sauvegarde": r"\b(sauvegarde|backup|restauration|restaurer)\b",
    "connexion": r"\b(connexion|connecter|authentification|login|mot de passe)\b",
    "licence": r"\b(licence|activation|souscription|abonnement|serial|serie)\b",
    "impression": r"\b(impression|imprimer|edition|pdf|apercu)\b",
    "utilisateur": r"\b(utilisateur|droits|profil|permission|acces)\b",
    "paie": r"\b(paie|paies|bulletin|salarie|dsn|cotisation)\b",
    "facture": r"\b(facture|facturation|avoir|devis|commande|client)\b",
    "OCR": r"\b(ocr|reconnaissance|numerisation)\b",
    "colonnage": r"\b(colonnage|colonne|classement|collation)\b",
    "mise à jour": r"\b(mise a jour|update|version|patch)\b",
    "installation": r"\b(installation|installer|reinstaller|setup)\b",
    "import": r"\b(import|export|migration|transfert)\b",
    "comptabilité": r"\b(comptabilite|ecriture|journal|lettrage)\b",
}

PRODUCT_PATTERNS = [
    (
        "Sage Gestion Commerciale",
        r"\b(gestion commerciale|gescom|sage 100 gestion commerciale)\b",
    ),
    ("Sage Comptabilité", r"\b(comptabilite|sage 100 compta|compta)\b"),
    ("Sage Paie", r"\b(paie|sage paie|sage 100 paie|sage payroll)\b"),
    ("Sage CRM", r"\b(sage crm|crm)\b"),
    ("Sage X3", r"\b(sage x3|x3)\b"),
    ("Sage 100", r"\b(sage 100|ligne 100|sage100)\b"),
    ("Sage 50", r"\b(sage 50|sage50|ciel)\b"),
]


@dataclass
class ProcessedArticle:
    original_index: int
    probleme: str
    produit: str
    cause_probable: str
    solution: str
    etapes_resolution: str
    mots_cles: str
    question_possible: str
    type_document: str
    source_url: str
    texte_rag: str
    rejet_raison: str = ""
    duplicate_reason: str = ""


def read_csv_robust(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    """Charge un CSV exporté depuis Selenium avec quelques tolérances d'encodage."""
    encodings = ["utf-8-sig", "utf-8", "cp1252", "latin1"]
    last_error: Exception | None = None

    for encoding in encodings:
        try:
            with path.open("r", encoding=encoding, newline="") as file:
                reader = csv.DictReader(file)
                if not reader.fieldnames:
                    return [], []
                rows = [{key: value or "" for key, value in row.items()} for row in reader]
                return rows, reader.fieldnames
        except Exception as exc:  # pragma: no cover - dépend du fichier d'entrée
            last_error = exc

    raise RuntimeError(f"Impossible de lire le CSV {path}: {last_error}")


def normalize_column_name(name: str) -> str:
    name = unicodedata.normalize("NFKC", str(name)).strip().lower()
    name = re.sub(r"^\ufeff", "", name)
    name = re.sub(r"\s+", "_", name)
    return name


def repair_broken_headings(text: str) -> str:
    """Répare uniquement les titres Sage connus fragmentés sur deux lignes."""
    if not text:
        return ""

    source_lines = str(text).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    repaired_lines: list[str] = []
    index = 0

    while index < len(source_lines):
        current = source_lines[index]
        if index + 1 < len(source_lines):
            current_stripped = current.strip()
            next_stripped = source_lines[index + 1].strip()
            joined_key = compact_text_key(current_stripped + next_stripped)
            if current_stripped.lower() == "r" and joined_key in {
                "resolution",
                "resume",
            }:
                repaired_lines.append(current_stripped + next_stripped)
                index += 2
                continue

        repaired_lines.append(current)
        index += 1

    repaired_text = "\n".join(repaired_lines)
    return re.sub(
        r"(?im)^\s*la\s+description\s*[:\-–—]?\s*$",
        "Description",
        repaired_text,
    )


def normalize_text(value: object) -> str:
    """Nettoie un champ texte sans inventer d'information."""
    if value is None:
        return ""

    text = str(value)
    if text.lower() in {"nan", "none", "null"}:
        return ""

    text = repair_broken_headings(unicodedata.normalize("NFKC", text))
    text = text.replace("\ufeff", " ")
    text = text.replace("\xa0", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e]", "", text)
    text = re.sub(r"[ \t]+", " ", text)

    for pattern in NOISE_PATTERNS:
        text = re.sub(pattern, "", text)

    lines = []
    previous = None
    for raw_line in text.split("\n"):
        line = raw_line.strip(" \t-•|")
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if is_artificial_text(line):
            continue
        if previous and line.lower() == previous.lower():
            continue
        lines.append(line)
        previous = line

    return "\n".join(lines).strip()


def compact_text(value: str) -> str:
    return re.sub(r"\s+", " ", normalize_text(value)).strip()


def strip_accents_lower(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    without_accents = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return without_accents.lower()


def is_artificial_text(value: str) -> bool:
    key = compact_text_key(value)
    return key in ARTIFICIAL_TEXT_VALUES


def compact_text_key(value: str) -> str:
    value = value.replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", strip_accents_lower(value)).strip()


def first_non_empty(*values: object) -> str:
    for value in values:
        cleaned = compact_text(str(value))
        if cleaned:
            return cleaned
    return ""


def get_existing_value(row: dict[str, str], column: str) -> str:
    return normalize_text(row.get(column, ""))


def header_regex(headers: Iterable[str]) -> re.Pattern[str]:
    escaped_headers = [re.escape(header) for header in headers]
    return re.compile(
        r"(?im)^\s*(?P<header>" + "|".join(escaped_headers) + r")\s*[:\-–—]?\s*$"
    )


def normalize_heading_key(value: str) -> str:
    """Normalise un titre de section pour une comparaison tolérante."""
    key = strip_accents_lower(unicodedata.normalize("NFKC", str(value)))
    key = re.sub(r"\s+", " ", key).strip()
    return re.sub(r"[\s:;,.\-–—]+$", "", key).strip()


def extract_section(text: str, wanted_headers: list[str]) -> str:
    """Extrait le contenu situé sous un titre de section connu."""
    if not text:
        return ""

    normalized_lines = normalize_text(repair_broken_headings(text)).split("\n")
    wanted = {normalize_heading_key(header) for header in wanted_headers}
    all_headers = {normalize_heading_key(header) for header in ALL_SECTION_HEADERS}
    stop_markers = {normalize_heading_key(marker) for marker in STOP_MARKERS}

    start_index = None
    for index, line in enumerate(normalized_lines):
        line_key = normalize_heading_key(line)
        if line_key in wanted:
            start_index = index + 1
            break

        inline_match = re.match(r"^\s*(.+?)\s*[:\-–—]\s*(\S.*)$", line)
        if inline_match and normalize_heading_key(inline_match.group(1)) in wanted:
            inline_value = inline_match.group(2).strip()
            remaining = normalized_lines[index + 1 :]
            section_lines = [inline_value]
            for remaining_line in remaining:
                remaining_key = normalize_heading_key(remaining_line)
                if remaining_key in all_headers or any(
                    remaining_key.startswith(marker) for marker in stop_markers
                ):
                    break
                section_lines.append(remaining_line)
            return normalize_text("\n".join(section_lines))

    if start_index is None:
        return ""

    section_lines = []
    for line in normalized_lines[start_index:]:
        line_key = normalize_heading_key(line)
        if line_key in all_headers or any(
            line_key.startswith(marker) for marker in stop_markers
        ):
            break
        section_lines.append(line)

    return normalize_text("\n".join(section_lines))


def extract_problem(row: dict[str, str]) -> str:
    problem = first_non_empty(
        row.get("titre_article", ""),
        row.get("titre_liste", ""),
    )
    if problem:
        return problem

    content = get_existing_value(row, "contenu_complet")
    for headers in (["description", "la description"], ["résumé", "resume"]):
        section = extract_section(content, headers)
        if section:
            return compact_text(section.split("\n", 1)[0])[:300]

    for line in content.split("\n"):
        line = compact_text(line)
        if line:
            return line[:300]
    return ""


def extract_cause(row: dict[str, str]) -> str:
    content = get_existing_value(row, "contenu_complet")
    extracted_cause = extract_section(content, CAUSE_HEADERS)
    if extracted_cause:
        return extracted_cause
    return get_existing_value(row, "cause")


def extract_solution(row: dict[str, str]) -> str:
    content = get_existing_value(row, "contenu_complet")
    extracted_solution = extract_section(content, SOLUTION_HEADERS)
    if extracted_solution:
        return extracted_solution
    return get_existing_value(row, "resolution")


def extract_procedure(row: dict[str, str]) -> str:
    """Extrait une section explicitement consacrée aux étapes ou à la procédure."""
    content = get_existing_value(row, "contenu_complet")
    return extract_section(content, PROCEDURE_HEADERS)


def clean_lines(text: str) -> list[str]:
    return [line.strip() for line in normalize_text(text).split("\n") if line.strip()]


def is_explicit_step(line: str) -> bool:
    return bool(
        re.search(
            r"^\s*((etape)\s*\d+|\d+\s*[\).:-]|[a-z][\).:-])\s+",
            strip_accents_lower(line),
            flags=re.IGNORECASE,
        )
    )


def strip_step_prefix(line: str) -> str:
    return re.sub(
        r"^\s*((étape|etape)\s*\d+\s*[:.-]?|\d+\s*[\).:-]|[a-z][\).:-])\s*",
        "",
        line,
        flags=re.IGNORECASE,
    ).strip()


def looks_like_action(line: str) -> bool:
    action_pattern = re.compile(
        r"\b("
        r"aller|allez|acceder|accedez|ouvrir|ouvrez|"
        r"cliquer|cliquez|selectionner|selectionnez|"
        r"verifier|verifiez|controler|controlez|"
        r"creer|creez|renommer|renommez|refaire|refaite|refaites|"
        r"lancer|lancez|executer|executez|installer|installez|"
        r"reinstaller|reinstallez|saisir|saisissez|"
        r"renseigner|renseignez|modifier|modifiez|cocher|cochez|"
        r"decocher|decochez|valider|validez|"
        r"redemarrer|redemarrez|supprimer|supprimez|"
        r"copier|copiez|coller|collez|telecharger|telechargez"
        r")\b",
        flags=re.IGNORECASE,
    )
    return bool(action_pattern.search(strip_accents_lower(line)))


def format_steps(lines: list[str]) -> str:
    return "\n".join(f"{index}. {line}" for index, line in enumerate(lines, start=1))


def extract_steps(solution: str) -> str:
    if not solution:
        return ""

    lines = clean_lines(solution)
    explicit_steps = [strip_step_prefix(line) for line in lines if is_explicit_step(line)]
    if explicit_steps:
        return format_steps(explicit_steps)

    action_lines = []
    for line in lines:
        normalized = strip_accents_lower(line)
        if normalized.startswith(("mise en garde", "remarque", "attention")):
            continue
        if normalized.endswith(":"):
            continue
        if looks_like_action(line):
            action_lines.append(line)

    if len(action_lines) >= 2:
        return format_steps(action_lines)

    numbered_items = re.findall(
        r"(?:(?:^|\n)\s*\d+[\).:-]\s+.+?)(?=\n\s*\d+[\).:-]\s+|\Z)",
        solution,
        flags=re.DOTALL,
    )
    numbered_lines = [strip_step_prefix(item.strip()) for item in numbered_items]
    return format_steps(numbered_lines) if numbered_lines else ""


def format_solution(solution: str) -> str:
    """Présente la solution sous forme lisible sans changer le sens du texte source."""
    lines = clean_lines(solution)
    if len(lines) <= 1:
        return compact_text(solution)

    formatted_lines = []
    for line in lines:
        if is_explicit_step(line):
            formatted_lines.append(f"- {strip_step_prefix(line)}")
        elif strip_accents_lower(line).endswith(":"):
            formatted_lines.append(line)
        elif looks_like_action(line):
            formatted_lines.append(f"- {line}")
        else:
            formatted_lines.append(line)

    return "\n".join(formatted_lines)


def detect_product(*texts: str) -> str:
    haystack = strip_accents_lower(" ".join(texts))
    for product, pattern in PRODUCT_PATTERNS:
        if re.search(pattern, haystack, flags=re.IGNORECASE):
            return product
    return "Sage / ERP"


def generate_keywords(*texts: str) -> str:
    haystack = strip_accents_lower(" ".join(texts))
    keywords = []

    for keyword, pattern in KEYWORD_PATTERNS.items():
        if re.search(pattern, haystack, flags=re.IGNORECASE):
            keywords.append(keyword)

    return ", ".join(dict.fromkeys(keywords))


def detect_document_type(probleme: str, solution: str, etapes: str) -> str:
    text = strip_accents_lower(f"{probleme} {solution} {etapes}")
    if re.search(r"\b(erreur|message|impossible|echec|incident|anomalie)\b", text):
        return "erreur_solution"
    if etapes or re.search(r"\b(etape|procedure|comment|configurer|installer)\b", text):
        return "procedure"
    if re.search(r"\b(question|pourquoi|faq|peut-on|comment)\b", text):
        return "faq"
    return "guide"


def build_rag_text(article: ProcessedArticle) -> str:
    sections = ["# Fiche article Sage", "", "## Problème", article.probleme]

    if article.cause_probable:
        sections.extend(["", "## Cause probable", article.cause_probable])
    if article.solution:
        sections.extend(["", "## Solution", article.solution])
    if (
        article.etapes_resolution
        and compact_text(article.etapes_resolution) != compact_text(article.solution)
    ):
        sections.extend(["", "## Étapes de résolution", article.etapes_resolution])

    sections.extend(["", "## Informations RAG", f"Produit Sage : {article.produit}"])
    if article.mots_cles:
        sections.append(f"Mots-clés : {article.mots_cles}")
    sections.extend(
        [
            f"Type de document : {article.type_document}",
            f"Source URL : {article.source_url}",
        ]
    )
    return "\n".join(sections)


def process_row(row: dict[str, str], original_index: int) -> ProcessedArticle:
    probleme = extract_problem(row)
    cause = extract_cause(row)
    raw_solution = extract_solution(row)
    raw_procedure = extract_procedure(row)
    solution = format_solution(raw_solution)
    content = get_existing_value(row, "contenu_complet")
    source_url = compact_text(row.get("url", ""))

    etapes = extract_steps(raw_procedure or raw_solution)
    if raw_procedure and not etapes:
        etapes = normalize_text(raw_procedure)
    if compact_text(etapes) == compact_text(solution):
        etapes = ""
    produit = detect_product(probleme, cause, solution, etapes, content)
    mots_cles = generate_keywords(probleme, cause, solution, etapes)
    question_possible = f"Comment résoudre : {probleme} ?" if probleme else ""
    type_document = detect_document_type(probleme, solution, etapes)

    article = ProcessedArticle(
        original_index=original_index,
        probleme=probleme,
        produit=produit,
        cause_probable=cause,
        solution=solution,
        etapes_resolution=etapes,
        mots_cles=mots_cles,
        question_possible=question_possible,
        type_document=type_document,
        source_url=source_url,
        texte_rag="",
    )
    article.texte_rag = build_rag_text(article)

    rejection_reasons = []
    if not probleme:
        rejection_reasons.append("Problème absent")
    if not source_url:
        rejection_reasons.append("URL source absente")
    has_solution = bool(compact_text(solution))
    has_steps = bool(compact_text(etapes))
    if not has_solution and not has_steps:
        rejection_reasons.append("Solution et étapes absentes")

    article.rejet_raison = "; ".join(dict.fromkeys(rejection_reasons))
    return article


def normalize_url_for_comparison(url: str) -> str:
    """Construit une clé prudente, basée sur solutionid lorsqu'il est disponible."""
    compact_url = re.sub(r"\s+", "", str(url or ""))
    if not compact_url:
        return ""

    parts = urlsplit(compact_url)
    query = parse_qs(parts.query, keep_blank_values=True)
    solution_ids = query.get("solutionid", [])
    if solution_ids and solution_ids[0]:
        return f"{parts.netloc.lower()}|solutionid={solution_ids[0]}"

    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            parts.query,
            "",
        )
    )


def remove_duplicates(articles: list[ProcessedArticle]) -> tuple[list[ProcessedArticle], list[ProcessedArticle]]:
    initial_rejected = [article for article in articles if article.rejet_raison]
    valid_articles = [article for article in articles if not article.rejet_raison]
    rejected_duplicates: list[ProcessedArticle] = []
    deduped: list[ProcessedArticle] = []
    seen_urls: set[str] = set()

    for article in valid_articles:
        url_key = normalize_url_for_comparison(article.source_url)
        if url_key and url_key in seen_urls:
            article.duplicate_reason = "Doublon URL"
            article.rejet_raison = "Doublon URL"
            rejected_duplicates.append(article)
            continue

        if url_key:
            seen_urls.add(url_key)
        deduped.append(article)

    return deduped, initial_rejected + rejected_duplicates


def articles_to_rows(articles: list[ProcessedArticle]) -> list[dict[str, str]]:
    rows = []
    for position, article in enumerate(articles, start=1):
        rows.append(
            {
                "id": f"sage_kb_{position:05d}",
                "probleme": article.probleme,
                "produit": article.produit,
                "cause_probable": article.cause_probable,
                "solution": article.solution,
                "etapes_resolution": article.etapes_resolution,
                "mots_cles": article.mots_cles,
                "question_possible": article.question_possible,
                "type_document": article.type_document,
                "source_url": article.source_url,
                "texte_rag": article.texte_rag,
                "original_index": article.original_index,
            }
        )
    return rows


def rejected_to_rows(articles: list[ProcessedArticle]) -> list[dict[str, str]]:
    rows = []
    for article in articles:
        rows.append(
            {
                "original_index": article.original_index,
                "probleme": article.probleme,
                "produit": article.produit,
                "cause_probable": article.cause_probable,
                "solution": article.solution,
                "etapes_resolution": article.etapes_resolution,
                "source_url": article.source_url,
                "raison_rejet": article.rejet_raison,
            }
        )
    return rows


def write_jsonl(path: Path, rag_rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8") as file:
        for row in rag_rows:
            record = {
                "id": row["id"],
                "text": row["texte_rag"],
                "metadata": {
                    "probleme": row["probleme"],
                    "produit": row["produit"],
                    "source_url": row["source_url"],
                    "type_document": row["type_document"],
                },
            }
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_csv_atomic(
    path: str | Path,
    rows: list[dict[str, str]],
    columns: list[str],
) -> None:
    """Écrit un CSV complet dans un temporaire avant remplacement atomique."""
    final_path = Path(path)
    final_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = final_path.with_suffix(final_path.suffix + ".tmp")

    try:
        with temporary_path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=columns,
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary_path, final_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def validate_final_rag_rows(rag_rows: list[dict[str, str]]) -> None:
    """Vérifie les invariants du dataset RAG avant toute écriture finale."""
    if len(RAG_COLUMNS) != 11 or len(set(RAG_COLUMNS)) != 11:
        raise ValueError("Le schéma RAG doit contenir exactement 11 colonnes uniques")

    expected_columns = set(RAG_COLUMNS)
    ids: set[str] = set()
    errors: list[str] = []

    for row_number, row in enumerate(rag_rows, start=2):
        if len(row) != 11 or set(row) != expected_columns:
            errors.append(f"ligne {row_number}: schéma différent des 11 colonnes attendues")

        article_id = compact_text(row.get("id", ""))
        if not article_id:
            errors.append(f"ligne {row_number}: id vide")
        elif article_id in ids:
            errors.append(f"ligne {row_number}: id dupliqué ({article_id})")
        else:
            ids.add(article_id)

        if not compact_text(row.get("source_url", "")):
            errors.append(f"ligne {row_number}: source_url vide")
        if not compact_text(row.get("probleme", "")):
            errors.append(f"ligne {row_number}: probleme vide")
        if not compact_text(row.get("solution", "")) and not compact_text(
            row.get("etapes_resolution", "")
        ):
            errors.append(f"ligne {row_number}: solution et étapes vides")

        for column, value in row.items():
            normalized_value = compact_text_key(str(value))
            if any(
                forbidden_text in normalized_value
                for forbidden_text in FORBIDDEN_ARTIFICIAL_TEXTS
            ):
                errors.append(
                    f"ligne {row_number}: texte artificiel interdit dans {column}"
                )

    if errors:
        preview = "\n- ".join(errors[:20])
        suffix = "\n- ..." if len(errors) > 20 else ""
        raise ValueError(f"Validation finale RAG échouée:\n- {preview}{suffix}")


def validate_and_prepare_rows(
    rows: list[dict[str, str]], fieldnames: list[str]
) -> tuple[list[dict[str, str]], set[str]]:
    normalized_fieldnames = [normalize_column_name(column) for column in fieldnames]
    missing_columns = EXPECTED_COLUMNS - set(normalized_fieldnames)

    prepared_rows = []
    for raw_row in rows:
        prepared = {}
        for original_key, value in raw_row.items():
            if original_key is None:
                continue
            prepared[normalize_column_name(original_key)] = normalize_text(value)

        for column in EXPECTED_COLUMNS:
            prepared.setdefault(column, "")

        prepared_rows.append(prepared)

    return prepared_rows, missing_columns


def print_stats(
    total_loaded: int,
    valid_rows: list[dict[str, str]],
    rejected_rows: list[dict[str, str]],
    duplicate_count: int,
    no_solution_or_steps_count: int,
) -> None:
    print("\n=== Statistiques de prétraitement ===")
    print(f"Nombre total d'articles chargés : {total_loaded}")
    print(f"Nombre d'articles valides : {len(valid_rows)}")
    print(f"Nombre d'articles rejetés : {len(rejected_rows)}")
    print(f"Nombre de doublons URL supprimés : {duplicate_count}")
    print(
        "Nombre d'articles sans solution et sans étapes : "
        f"{no_solution_or_steps_count}"
    )

    print("\nRépartition par produit Sage :")
    if not valid_rows:
        print("- Aucun article valide")
    else:
        counts: dict[str, int] = {}
        for row in valid_rows:
            counts[row["produit"]] = counts.get(row["produit"], 0) + 1
        for produit, count in sorted(counts.items(), key=lambda item: item[1], reverse=True):
            print(f"- {produit} : {count}")


def main() -> None:
    input_path = Path(INPUT_FILE)
    if not input_path.exists():
        raise SystemExit(f"Fichier introuvable : {input_path.resolve()}")

    raw_rows, raw_fieldnames = read_csv_robust(input_path)
    total_loaded = len(raw_rows)
    rows, missing_original_columns = validate_and_prepare_rows(raw_rows, raw_fieldnames)

    if missing_original_columns:
        print(
            "Colonnes absentes dans le fichier brut, créées à vide : "
            + ", ".join(sorted(missing_original_columns))
        )

    processed = [
        process_row(row, original_index=index + 2)
        for index, row in enumerate(rows)
    ]

    no_solution_or_steps_count = sum(
        1
        for article in processed
        if not compact_text(article.solution) and not compact_text(article.etapes_resolution)
    )
    valid_articles, rejected_articles = remove_duplicates(processed)
    duplicate_count = sum(
        1
        for article in rejected_articles
        if article.rejet_raison == "Doublon URL"
    )

    clean_rows = articles_to_rows(valid_articles)
    rejected_rows = rejected_to_rows(rejected_articles)
    rag_rows = [{column: row.get(column, "") for column in RAG_COLUMNS} for row in clean_rows]

    clean_columns = RAG_COLUMNS + ["original_index"]
    rejected_columns = [
        "original_index",
        "probleme",
        "produit",
        "cause_probable",
        "solution",
        "etapes_resolution",
        "source_url",
        "raison_rejet",
    ]

    validate_final_rag_rows(rag_rows)
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    write_csv_atomic(OUTPUT_RAG, rag_rows, RAG_COLUMNS)
    write_csv_atomic(OUTPUT_REJECTED, rejected_rows, rejected_columns)
    if GENERATE_CLEAN_FILE:
        write_csv_atomic(OUTPUT_CLEAN, clean_rows, clean_columns)

    if GENERATE_JSONL:
        write_jsonl(Path(OUTPUT_JSONL), rag_rows)

    print_stats(
        total_loaded=total_loaded,
        valid_rows=rag_rows,
        rejected_rows=rejected_rows,
        duplicate_count=duplicate_count,
        no_solution_or_steps_count=no_solution_or_steps_count,
    )

    print("\nFichiers générés :")
    print(f"- {OUTPUT_RAG}")
    print(f"- {OUTPUT_REJECTED}")
    if GENERATE_CLEAN_FILE:
        print(f"- {OUTPUT_CLEAN}")
    if GENERATE_JSONL:
        print(f"- {OUTPUT_JSONL}")


if __name__ == "__main__":
    main()
