"""Teste Gemini indépendamment de PostgreSQL, ChromaDB et du pipeline RAG."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]


def main() -> int:
    load_dotenv(BACKEND_DIR / ".env", override=False)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest").strip()
    timeout_seconds = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
    if not api_key:
        print("ÉCHEC : GEMINI_API_KEY est absente de apps/backend/.env.", file=sys.stderr)
        return 1
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
        )
        response = client.models.generate_content(
            model=model,
            contents="Réponds en français en une phrase : quel est le rôle d’un ERP ?",
            config=types.GenerateContentConfig(max_output_tokens=512, temperature=0.1),
        )
        if not (response.text or "").strip():
            print("ÉCHEC : Gemini a retourné une réponse vide.", file=sys.stderr)
            return 1
        print(f"SUCCÈS : connexion Gemini validée avec le modèle {model}.")
        return 0
    except Exception as error:
        status_code = getattr(error, "status_code", None) or getattr(error, "code", None)
        suffix = f" (statut {status_code})" if isinstance(status_code, int) else ""
        print(f"ÉCHEC : connexion Gemini impossible{suffix}.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
