from __future__ import annotations

import os
from pathlib import Path

import chromadb
from chromadb.errors import NotFoundError
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer


BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "./chroma_db")
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "sage_knowledge_base")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)

TEST_QUESTION = "Erreur lors de l'ouverture de Sage 100"


def resolve_backend_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return BACKEND_DIR / path


def distance_to_score(distance: float | None) -> float | None:
    if distance is None:
        return None
    return max(0.0, min(1.0, 1.0 / (1.0 + float(distance))))


def solution_excerpt(document: str, max_chars: int = 350) -> str:
    marker = "## Solution"
    if marker in document:
        excerpt = document.split(marker, 1)[1].strip()
        next_section = excerpt.find("\n## ")
        if next_section != -1:
            excerpt = excerpt[:next_section].strip()
    else:
        excerpt = document.strip()

    excerpt = " ".join(excerpt.split())
    if len(excerpt) > max_chars:
        return excerpt[: max_chars - 3].rstrip() + "..."
    return excerpt


def main() -> None:
    print("=== Test recherche ChromaDB ===")
    print(f"Question : {TEST_QUESTION}")

    chroma_path = resolve_backend_path(CHROMA_DB_DIR)
    client = chromadb.PersistentClient(path=str(chroma_path))

    try:
        collection = client.get_collection(CHROMA_COLLECTION)
    except NotFoundError as exc:
        raise SystemExit(
            "Collection ChromaDB introuvable. "
            "Exécutez d'abord : python apps/backend/scripts/build_chroma.py"
        ) from exc

    model = SentenceTransformer(EMBEDDING_MODEL)
    query_embedding = model.encode(TEST_QUESTION).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3,
        include=["documents", "metadatas", "distances"],
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    if not documents:
        print("Aucun résultat trouvé.")
        return

    for index, document in enumerate(documents, start=1):
        metadata = metadatas[index - 1] if index - 1 < len(metadatas) else {}
        distance = distances[index - 1] if index - 1 < len(distances) else None
        score = distance_to_score(distance)

        print(f"\n--- Résultat {index} ---")
        print(f"Problème : {metadata.get('probleme', 'Non précisé')}")
        print(f"Produit : {metadata.get('produit', 'Non précisé')}")
        if distance is not None:
            print(f"Distance : {distance:.4f}")
        if score is not None:
            print(f"Score approximatif : {score:.4f}")
        print(f"Extrait solution : {solution_excerpt(document)}")
        print(f"Source URL : {metadata.get('source_url', '')}")


if __name__ == "__main__":
    main()
