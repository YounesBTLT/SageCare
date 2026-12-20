"""Lecture seule de l'index Chroma canonique."""
import json
from dataclasses import dataclass,field
from functools import lru_cache
from typing import Any
from apps.backend.app.core.config import settings
from apps.backend.app.services import embedding_service
from apps.backend.app.services.ticket_service import TicketServiceError

class VectorSearchError(TicketServiceError): pass
@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id:str;article_uid:str;text:str;score:float;source_url:str;title:str;produit:str;section:str;metadata:dict[str,Any]=field(default_factory=dict)

def _manifest():
    try:return json.loads(settings.rag_manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:raise VectorSearchError("VECTOR_STORE_UNAVAILABLE","Manifeste vectoriel indisponible",503) from exc

@lru_cache(maxsize=1)
def get_collection():
    manifest=_manifest()
    if manifest.get("collection_name")!=settings.rag_collection_name or manifest.get("embedding_model")!=settings.embedding_model_name or int(manifest.get("embedding_dimension",0))!=settings.embedding_dimension:
        raise VectorSearchError("VECTOR_STORE_UNAVAILABLE","Index vectoriel incompatible avec la configuration",503)
    try:
        import chromadb
        collection=chromadb.PersistentClient(path=str(settings.chroma_persist_directory)).get_collection(settings.rag_collection_name)
        if collection.count()<1:raise RuntimeError("collection vide")
        return collection
    except VectorSearchError:raise
    except Exception as exc:raise VectorSearchError("VECTOR_STORE_UNAVAILABLE","Index vectoriel indisponible",503) from exc

def cosine_distance_to_score(distance:float)->float:return max(-1.0,min(1.0,1.0-float(distance)))
def search_similar_chunks(query:str,top_k:int|None=None)->list[RetrievedChunk]:
    limit=min(top_k or settings.rag_top_k,20);vector=embedding_service.embed_query(query)
    try:raw=get_collection().query(query_embeddings=[vector],n_results=limit,include=["documents","metadatas","distances"])
    except VectorSearchError:raise
    except Exception as exc:raise VectorSearchError("VECTOR_STORE_UNAVAILABLE","Recherche vectorielle indisponible",503) from exc
    ids=(raw.get("ids")or[[]])[0];docs=(raw.get("documents")or[[]])[0];metas=(raw.get("metadatas")or[[]])[0];distances=(raw.get("distances")or[[]])[0]
    found=[];seen=set()
    for chunk_id,text,metadata,distance in zip(ids,docs,metas,distances):
        metadata=metadata or {};score=cosine_distance_to_score(distance);key=(metadata.get("article_id")," ".join((text or "").split()).lower())
        if score<settings.rag_min_score or key in seen:continue
        seen.add(key);found.append(RetrievedChunk(str(chunk_id),str(metadata.get("article_id")or""),str(text or""),score,str(metadata.get("source_url")or""),str(metadata.get("probleme")or""),str(metadata.get("produit")or""),str(metadata.get("section")or""),dict(metadata)))
    return sorted(found,key=lambda item:item.score,reverse=True)
