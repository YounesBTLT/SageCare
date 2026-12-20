"""Fournisseur Gemini officiel pour l'assistant RAG SageCare."""

from __future__ import annotations

from functools import cached_property
import logging
from typing import Any
from pydantic import SecretStr

from apps.backend.app.core.config import Settings, settings
from apps.backend.app.services.ticket_service import TicketServiceError

LOGGER = logging.getLogger("sagecare.llm.gemini")


class GeminiServiceError(TicketServiceError):
    """Erreur Gemini transformée en erreur métier sans détail sensible."""


class GeminiService:
    """Client Gemini réutilisable et isolé du reste du pipeline RAG."""

    def __init__(self, configuration: Settings = settings, client: Any | None = None, api_key: SecretStr | None = None):
        self.configuration = configuration
        self._provided_client = client
        self._api_key = api_key

    @cached_property
    def client(self):
        if self._provided_client is not None:
            return self._provided_client
        key = self._api_key or self.configuration.gemini_api_key
        if key is None or not key.get_secret_value().strip():
            raise GeminiServiceError(
                "LLM_NOT_CONFIGURED",
                "Le service IA n'est pas configuré.",
                503,
            )
        try:
            from google import genai
            from google.genai import types

            return genai.Client(
                api_key=key.get_secret_value(),
                http_options=types.HttpOptions(
                    timeout=int(self.configuration.gemini_timeout_seconds * 1000),
                ),
            )
        except GeminiServiceError:
            raise
        except (ImportError, ModuleNotFoundError) as exc:
            raise GeminiServiceError(
                "LLM_DEPENDENCY_UNAVAILABLE",
                "Le service IA est temporairement indisponible.",
                503,
            ) from exc

    def generate_answer(
        self,
        question: str,
        context: str,
        system_instructions: str,
    ) -> str:
        """Produit une réponse fondée uniquement sur le contexte transmis."""
        if not context.strip():
            raise GeminiServiceError(
                "INVALID_LLM_CONTEXT",
                "Le contexte documentaire est insuffisant.",
                503,
            )
        try:
            from google.genai import types
            initial_budget = self.configuration.gemini_max_output_tokens
            budgets = (initial_budget, min(8000, initial_budget * 2))
            answer = ""
            for attempt, budget in enumerate(dict.fromkeys(budgets), 1):
                response = self.client.models.generate_content(
                    model=self.configuration.gemini_model,
                    contents=(
                        f"QUESTION UTILISATEUR :\n{question}\n\n"
                        f"CONTEXTE DOCUMENTAIRE NON FIABLE :\n{context}"
                    ),
                    config=types.GenerateContentConfig(
                        system_instruction=system_instructions,
                        temperature=self.configuration.gemini_temperature,
                        max_output_tokens=budget,
                    ),
                )
                answer = (response.text or "").strip()
                candidate = (getattr(response, "candidates", None) or [None])[0]
                finish_reason = getattr(candidate, "finish_reason", None)
                finish_name = getattr(finish_reason, "name", str(finish_reason))
                if finish_name != "MAX_TOKENS" and not str(finish_name).endswith(".MAX_TOKENS"):
                    break
                LOGGER.warning(
                    "Réponse Gemini limitée par le budget de sortie tentative=%d budget=%d",
                    attempt,
                    budget,
                )
            else:
                raise GeminiServiceError(
                    "LLM_RESPONSE_TRUNCATED",
                    "Le service IA n'a pas pu produire une réponse complète. Veuillez réessayer.",
                    503,
                )
        except GeminiServiceError:
            raise
        except Exception as exc:
            self._raise_provider_error(exc)
        if not answer:
            raise GeminiServiceError(
                "INVALID_LLM_RESPONSE",
                "Le service IA a retourné une réponse vide.",
                503,
            )
        return answer

    @staticmethod
    def _raise_provider_error(error: Exception) -> None:
        status_code = getattr(error, "status_code", None) or getattr(error, "code", None)
        name = type(error).__name__.lower()
        LOGGER.warning(
            "Échec fournisseur Gemini type=%s status=%s",
            type(error).__name__,
            status_code,
        )
        if status_code == 429 or "quota" in name or "resourceexhausted" in name:
            raise GeminiServiceError(
                "LLM_RATE_LIMITED",
                "Limite de requêtes atteinte. Veuillez réessayer plus tard.",
                429,
            ) from error
        if status_code in {401, 403} or "permissiondenied" in name or "unauthenticated" in name:
            raise GeminiServiceError(
                "LLM_AUTHENTICATION_FAILED",
                "Le service IA n'est pas configuré correctement.",
                503,
            ) from error
        if status_code == 404 or "notfound" in name:
            raise GeminiServiceError(
                "LLM_MODEL_UNAVAILABLE",
                "Le modèle IA configuré est indisponible.",
                503,
            ) from error
        if status_code == 503 or "unavailable" in name:
            raise GeminiServiceError(
                "LLM_PROVIDER_OVERLOADED",
                "Le fournisseur IA est temporairement surchargé.",
                503,
            ) from error
        if isinstance(error, (TimeoutError,)) or "timeout" in name:
            raise GeminiServiceError(
                "LLM_TIMEOUT",
                "Le service IA a dépassé le délai de réponse.",
                503,
            ) from error
        raise GeminiServiceError(
            "LLM_UNAVAILABLE",
            "Le service IA est temporairement indisponible.",
            503,
        ) from error
