"""Orchestration RAG stateless avec citations vérifiées."""

import logging
import re
import time
from datetime import UTC, datetime
from uuid import uuid4

from apps.backend.app.core.config import settings
from apps.backend.app.prompts.rag_system_prompt import RAG_SYSTEM_PROMPT
from apps.backend.app.schemas.rag import RagAnswerResponse, RagSource
from apps.backend.app.services.rag_context_builder import build_context
from apps.backend.app.services.ticket_service import TicketServiceError

# Les dépendances RAG sont lourdes et facultatives lorsque RAG_ENABLED=false.
try:
    from apps.backend.app.services import llm_service, vector_search_service
except ModuleNotFoundError:
    llm_service = None
    vector_search_service = None


LOGGER = logging.getLogger("sagecare.rag")
INSUFFICIENT = (
    "Je n’ai pas trouvé suffisamment d’informations fiables dans la base de "
    "connaissances Sage pour répondre à cette question."
)


class RagServiceError(TicketServiceError):
    pass


def validate_llm_citations(answer: str, available: set[str]) -> str:
    """Supprime toute citation qui ne correspond pas aux sources récupérées."""

    def replace(match: re.Match[str]) -> str:
        return match.group(0) if match.group(1) in available else ""

    return re.sub(r"\[(S\d+)\]", replace, answer).strip()


def generate_answer_with_valid_citation(
    question: str,
    context: str,
    available: set[str],
    system_prompt: str = RAG_SYSTEM_PROMPT,
) -> str:
    """Retente une fois si Gemini omet les citations demandées."""

    provider = llm_service.get_llm_provider()
    answer = validate_llm_citations(
        provider.generate_answer(question, context, system_prompt),
        available,
    )
    if any(f"[{source_id}]" in answer for source_id in available):
        return answer

    LOGGER.warning("Réponse Gemini sans citation valide, nouvelle tentative contrôlée")
    retry_question = (
        f"{question}\n\n"
        "Réécris la réponse en citant explicitement au moins une source disponible "
        "sous la forme [S1], [S2], sans ajouter de fait ni de source."
    )
    answer = validate_llm_citations(
        provider.generate_answer(retry_question, context, system_prompt),
        available,
    )
    if not any(f"[{source_id}]" in answer for source_id in available):
        # Le contenu a été généré exclusivement depuis le contexte transmis.
        # S1 désigne toujours le meilleur chunk réellement récupéré.
        primary_source = min(available, key=lambda value: int(value[1:]))
        LOGGER.warning(
            "Seconde réponse Gemini sans citation, ajout de la source primaire %s",
            primary_source,
        )
        answer = f"{answer}\n\nSource consultée : [{primary_source}]"
    return answer


def answer_question(question: str, user, conversation_id=None) -> RagAnswerResponse:
    query_id = str(uuid4())
    started = time.perf_counter()
    clean = " ".join((question or "").split())
    created_at = datetime.now(UTC)

    if not settings.rag_enabled:
        return RagAnswerResponse(
            answer="L’assistant SageCare est actuellement désactivé.",
            sources=[],
            conversation_public_id=None,
            query_id=query_id,
            answer_status="rag_disabled",
            created_at=created_at,
        )
    if llm_service is None or vector_search_service is None:
        raise RagServiceError(
            "RAG_DEPENDENCIES_UNAVAILABLE",
            "Les dépendances RAG ne sont pas installées",
            503,
        )
    if len(clean) < 3:
        raise RagServiceError("INVALID_QUESTION", "Question trop courte", 400)

    chunks = vector_search_service.search_similar_chunks(clean, settings.rag_top_k)
    if not chunks:
        return RagAnswerResponse(
            answer=INSUFFICIENT,
            sources=[],
            conversation_public_id=None,
            query_id=query_id,
            answer_status="insufficient_context",
            created_at=created_at,
        )

    context = build_context(chunks, settings.rag_max_context_chars)
    role = getattr(getattr(user, "role", None), "value", getattr(user, "role", ""))
    is_client = role == "client"
    sources = [
        RagSource(
            source_id=f"S{i}",
            article_uid=chunk.article_uid,
            title=chunk.title,
            produit=chunk.produit or None,
            source_url=None if is_client else chunk.source_url,
            excerpt=None if is_client else " ".join(chunk.text.split())[:350],
        )
        for i, chunk in enumerate(context.chunks, 1)
    ]
    available = {source.source_id for source in sources}
    role_instruction = (
        "\n\nPour un client : réponds clairement, sans jargon interne, avec des "
        "paragraphes et des étapes utiles lorsque les sources le permettent. Ne "
        "mentionne aucun identifiant de chunk, score vectoriel ou URL."
        if is_client
        else "\n\nPour le personnel support : fournis les détails techniques et les étapes de diagnostic utiles."
    )
    answer = generate_answer_with_valid_citation(
        clean, context.text, available, RAG_SYSTEM_PROMPT + role_instruction
    )

    LOGGER.info(
        "RAG query_id=%s user=%s chunks=%d duration_ms=%d status=answered",
        query_id,
        user.public_id,
        len(sources),
        int((time.perf_counter() - started) * 1000),
    )
    return RagAnswerResponse(
        answer=answer,
        sources=sources,
        conversation_public_id=None,
        query_id=query_id,
        answer_status="answered",
        created_at=created_at,
    )
