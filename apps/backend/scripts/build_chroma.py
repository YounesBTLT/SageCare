from __future__ import annotations

import os
import sys
from pathlib import Path

import chromadb
import pandas as pd
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parents[1]
sys.path.append(str(BACKEND_DIR))
sys.path.insert(0, str(PROJECT_DIR))

from shared.python.paths import RAG_DATASET_FILE  # noqa: E402

load_dotenv(BACKEND_DIR / ".env")

CSV_PATH = RAG_DATASET_FILE
CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "./chroma_db")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "sage_knowledge_base")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)

REQUIRED_COLUMNS = [
    "id",
    "probleme",
    "produit",
    "source_url",
    "type_document",
    "texte_rag",
]


def resolve_backend_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return BACKEND_DIR / path


def clean_value(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def validate_columns(df: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError("Colonnes obligatoires absentes : " + ", ".join(missing))


def main() -> None:
    print("=== Construction ChromaDB Sage KnowledgeBase ===")
    print(f"CSV source : {CSV_PATH}")
    print(f"Modèle embeddings : {EMBEDDING_MODEL}")

    if not CSV_PATH.exists():
        raise SystemExit(f"Fichier introuvable : {CSV_PATH}")

    df = pd.read_csv(CSV_PATH, dtype=str, keep_default_na=False)
    validate_columns(df)
    df = df.fillna("")

    chroma_path = resolve_backend_path(CHROMA_DB_DIR)
    chroma_path.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(chroma_path))
    collection = client.get_or_create_collection(name=CHROMA_COLLECTION)

    model = SentenceTransformer(EMBEDDING_MODEL)

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, str]] = []

    ignored = 0
    for row_number, row in df.iterrows():
        article_id = clean_value(row["id"])
        text = clean_value(row["texte_rag"])

        if not article_id or not text:
            ignored += 1
            print(f"Ligne {row_number + 2} ignorée : id ou texte_rag vide")
            continue

        if article_id in ids:
            ignored += 1
            continue

        ids.append(article_id)
        documents.append(text)
        metadatas.append(
            {
                "probleme": clean_value(row["probleme"]),
                "produit": clean_value(row["produit"]) or "Sage / ERP",
                "source_url": clean_value(row["source_url"]),
                "type_document": clean_value(row["type_document"]),
            }
        )

    indexed = 0
    if documents:
        embeddings = model.encode(documents, show_progress_bar=True).tolist()
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        indexed = len(ids)

    print("\n=== Résultat indexation ChromaDB ===")
    print(f"Articles dans le CSV : {len(df)}")
    print(f"Articles indexés maintenant : {indexed}")
    print(f"Articles ignorés : {ignored}")
    print(f"Total dans la collection : {collection.count()}")
    print(f"Collection : {CHROMA_COLLECTION}")
    print(f"Dossier ChromaDB : {chroma_path}")


if __name__ == "__main__":
    main()
