"""Abstraction minimale et sélection du fournisseur LLM."""
from typing import Protocol
import httpx
from pydantic import SecretStr
from apps.backend.app.core.config import settings
from apps.backend.app.services import ai_settings_service
from apps.backend.app.services.ticket_service import TicketServiceError

class LLMServiceError(TicketServiceError):pass
class LLMProvider(Protocol):
    def generate_answer(self,question:str,context:str,system_prompt:str)->str:...

class OpenAIProvider:
    endpoint="https://api.openai.com/v1/responses"
    def __init__(self, api_key: SecretStr):self.api_key=api_key
    def generate_answer(self,question:str,context:str,system_prompt:str)->str:
        key=self.api_key.get_secret_value().strip()
        if not key:raise LLMServiceError("LLM_UNAVAILABLE","Fournisseur LLM non configuré",503)
        payload={"model":settings.llm_model,"instructions":system_prompt,"input":f"QUESTION UTILISATEUR :\n{question}\n\nCONTEXTE DOCUMENTAIRE :\n{context}","temperature":settings.llm_temperature,"max_output_tokens":settings.llm_max_tokens}
        try:
            response=httpx.post(self.endpoint,json=payload,headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},timeout=settings.llm_timeout_seconds)
        except httpx.TimeoutException as exc:raise LLMServiceError("LLM_TIMEOUT","Le fournisseur LLM a dépassé le délai",503) from exc
        except httpx.HTTPError as exc:raise LLMServiceError("LLM_UNAVAILABLE","Fournisseur LLM indisponible",503) from exc
        if response.status_code==429:raise LLMServiceError("LLM_RATE_LIMITED","Quota LLM temporairement atteint",429)
        if response.status_code in {401,403}:raise LLMServiceError("LLM_UNAVAILABLE","Fournisseur LLM non configuré",503)
        if response.status_code>=400:raise LLMServiceError("LLM_UNAVAILABLE","Fournisseur LLM indisponible",503)
        try:
            data=response.json();parts=[]
            for output in data.get("output",[]):
                for content in output.get("content",[]):
                    if content.get("type")=="output_text" and content.get("text"):parts.append(content["text"])
            answer="\n".join(parts).strip()
        except Exception as exc:raise LLMServiceError("INVALID_LLM_RESPONSE","Réponse LLM invalide",503) from exc
        if not answer:raise LLMServiceError("INVALID_LLM_RESPONSE","Réponse LLM vide",503)
        return answer

def get_llm_provider()->LLMProvider:
    provider,key=ai_settings_service.resolve_active_configuration()
    if provider=="openai":return OpenAIProvider(key)
    if provider=="gemini":
        from apps.backend.app.services.gemini_service import GeminiService
        return GeminiService(api_key=key)
    raise LLMServiceError("LLM_UNAVAILABLE","Fournisseur LLM inconnu",503)
