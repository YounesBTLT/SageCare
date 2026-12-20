from datetime import UTC,datetime
from types import ModuleType,SimpleNamespace
import sys
from uuid import uuid4
import pytest
from pydantic import ValidationError
from apps.backend.app.api.dependencies import get_current_user
from apps.backend.app.core.config import settings
from apps.backend.app.schemas.rag import RagAnswerResponse,RagQueryRequest
from apps.backend.app.services import embedding_service,rag_service,vector_search_service
from apps.backend.app.services.rag_context_builder import build_context
from apps.backend.app.services.vector_search_service import RetrievedChunk

def chunk(identifier="c1",article="a1",text="Solution utile",score=.8):return RetrievedChunk(identifier,article,text,score,"https://fr-kb.sage.com/source","Erreur Sage","Sage 100","solution",{})
def test_question_validation():
    with pytest.raises(ValidationError):RagQueryRequest(question="  ")
    with pytest.raises(ValidationError):RagQueryRequest(question="x"*2001)
def test_embedding_model_is_cached(monkeypatch):
    embedding_service.get_embedding_model.cache_clear();calls=[]
    class Model:
        def __init__(self,*a,**k):calls.append(1)
    fake=ModuleType("sentence_transformers");fake.SentenceTransformer=Model
    monkeypatch.setitem(sys.modules,"sentence_transformers",fake)
    embedding_service.get_embedding_model();embedding_service.get_embedding_model();assert len(calls)==1
    embedding_service.get_embedding_model.cache_clear()
def test_embedding_dimension(monkeypatch):
    monkeypatch.setattr(embedding_service,"get_embedding_model",lambda:SimpleNamespace(encode=lambda *_a,**_k:[0.0]*384));assert len(embedding_service.embed_query("question"))==384
def test_cosine_score_and_filter(monkeypatch):
    monkeypatch.setattr(embedding_service,"embed_query",lambda _:[0.0]*384);monkeypatch.setattr(settings,"rag_min_score",.45)
    raw={"ids":[["c1","c2"]],"documents":[["bon","faible"]],"metadatas":[[{"article_id":"a1","source_url":"https://x","probleme":"P"},{"article_id":"a2"}]],"distances":[[.2,.8]]}
    monkeypatch.setattr(vector_search_service,"get_collection",lambda:SimpleNamespace(query=lambda **_:raw));items=vector_search_service.search_similar_chunks("q",2);assert len(items)==1 and items[0].score==pytest.approx(.8)
def test_context_is_deduplicated_and_limited():
    result=build_context([chunk(),chunk("c2")],300);assert len(result.chunks)==1 and len(result.text)<=300
def test_unknown_citation_is_removed():assert "[S9]" not in rag_service.validate_llm_citations("Voir [S1] et [S9]",{"S1"})
def test_missing_citation_is_retried_once(monkeypatch):
    answers=iter(["Procédure sans citation","Procédure corrigée [S1]"])
    provider=SimpleNamespace(generate_answer=lambda *_:next(answers))
    monkeypatch.setattr(rag_service.llm_service,"get_llm_provider",lambda:provider)
    assert rag_service.generate_answer_with_valid_citation("Question","[S1] contexte",{"S1"}).endswith("[S1]")

def test_unknown_citations_are_removed_and_primary_source_is_added(monkeypatch):
    provider=SimpleNamespace(generate_answer=lambda *_:"Réponse avec source inventée [S9]")
    monkeypatch.setattr(rag_service.llm_service,"get_llm_provider",lambda:provider)
    answer=rag_service.generate_answer_with_valid_citation("Question","[S1] contexte",{"S1"})
    assert "[S9]" not in answer
    assert answer.endswith("[S1]")
def test_no_context_returns_insufficient(monkeypatch):
    called=False
    def forbidden_provider():
        nonlocal called
        called=True
        raise AssertionError("Gemini ne doit pas être appelé sans contexte")
    monkeypatch.setattr(settings,"rag_enabled",True);monkeypatch.setattr(vector_search_service,"search_similar_chunks",lambda *_:[]);monkeypatch.setattr(rag_service.llm_service,"get_llm_provider",forbidden_provider);result=rag_service.answer_question("Question Sage",SimpleNamespace(public_id=uuid4()));assert result.answer_status=="insufficient_context" and result.sources==[] and not called
def test_llm_receives_context_and_client_sources_are_redacted(monkeypatch):
    monkeypatch.setattr(settings,"rag_enabled",True);monkeypatch.setattr(vector_search_service,"search_similar_chunks",lambda *_:[chunk()]);provider=SimpleNamespace(generate_answer=lambda question,context,prompt:"Procédure fiable [S1]");monkeypatch.setattr(rag_service.llm_service,"get_llm_provider",lambda:provider);result=rag_service.answer_question("Question Sage",SimpleNamespace(public_id=uuid4(),role="client"));assert result.answer_status=="answered" and result.sources[0].source_url is None and result.sources[0].excerpt is None

def test_technician_sources_keep_url_and_excerpt(monkeypatch):
    monkeypatch.setattr(settings,"rag_enabled",True);monkeypatch.setattr(vector_search_service,"search_similar_chunks",lambda *_:[chunk()]);provider=SimpleNamespace(generate_answer=lambda *_:"Procédure fiable [S1]");monkeypatch.setattr(rag_service.llm_service,"get_llm_provider",lambda:provider);result=rag_service.answer_question("Question Sage",SimpleNamespace(public_id=uuid4(),role="technician"));assert result.sources[0].source_url.startswith("https://") and result.sources[0].excerpt
def test_route_requires_authentication(client):assert client.post("/api/v1/rag/query",json={"question":"Question Sage"}).status_code==401
def test_route_never_exposes_embedding_or_prompt(client):
    user=SimpleNamespace(public_id=uuid4(),role="client");client.app.dependency_overrides[get_current_user]=lambda:user
    response=RagAnswerResponse(answer="Indisponible",sources=[],conversation_public_id=None,query_id="q",answer_status="rag_disabled",created_at=datetime.now(UTC))
    from apps.backend.app.api.v1.endpoints import rag
    original=rag.rag_service.answer_question;rag.rag_service.answer_question=lambda *_:response
    try:
        payload=client.post("/api/v1/rag/query",json={"question":"Question Sage"});assert payload.status_code==200;assert not {"embedding","system_prompt","context","api_key"}&payload.json().keys()
    finally:rag.rag_service.answer_question=original;client.app.dependency_overrides.pop(get_current_user,None)

def test_rag_health_never_exposes_secrets(client, monkeypatch):
    monkeypatch.setattr(settings,"rag_enabled",True)
    monkeypatch.setattr(settings,"llm_provider","gemini")
    payload=client.get("/api/v1/health/rag")
    assert payload.status_code==200
    serialized=payload.text.lower()
    assert not {"gemini_api_key","llm_api_key","chroma_persist_directory","rag_manifest_path"} & payload.json().keys()
    assert "api_key" not in serialized and "vector_store" in payload.json()
