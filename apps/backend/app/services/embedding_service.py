"""Embedding des questions avec le modèle canonique de l'index Sage."""
import logging
from functools import lru_cache
from apps.backend.app.core.config import settings
from apps.backend.app.services.ticket_service import TicketServiceError
LOGGER=logging.getLogger("sagecare.rag.embedding")

class EmbeddingServiceError(TicketServiceError): pass

@lru_cache(maxsize=1)
def get_embedding_model():
    try:
        from sentence_transformers import SentenceTransformer
        LOGGER.info("Chargement local du modèle d'embedding %s",settings.embedding_model_name)
        return SentenceTransformer(settings.embedding_model_name,local_files_only=True,device="cpu")
    except Exception as exc:
        raise EmbeddingServiceError("EMBEDDING_MODEL_UNAVAILABLE","Modèle d'embedding indisponible",503) from exc

def embed_query(text:str)->list[float]:
    clean=(text or "").strip()
    if not clean: raise EmbeddingServiceError("INVALID_QUESTION","Question vide",400)
    try: vector=get_embedding_model().encode(clean,normalize_embeddings=True)
    except EmbeddingServiceError: raise
    except Exception as exc: raise EmbeddingServiceError("EMBEDDING_MODEL_UNAVAILABLE","Embedding impossible",503) from exc
    values=[float(value) for value in (vector.tolist() if hasattr(vector,"tolist") else vector)]
    if len(values)!=settings.embedding_dimension: raise EmbeddingServiceError("EMBEDDING_DIMENSION_MISMATCH","Dimension d'embedding incompatible",503)
    return values
