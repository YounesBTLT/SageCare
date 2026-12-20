"""Contrats publics de configuration de l'assistant IA."""

from typing import Literal
from pydantic import BaseModel, Field, SecretStr

LLMProviderName = Literal["gemini", "openai"]


class AISettingsStatus(BaseModel):
    provider: LLMProviderName
    api_key_configured: bool
    api_key_masked: str | None = None
    source: Literal["database", "environment", "none"]


class AISettingsUpdate(BaseModel):
    provider: LLMProviderName
    api_key: SecretStr = Field(min_length=8, max_length=1000)


class AISettingsTestRequest(AISettingsUpdate):
    pass


class AISettingsTestResponse(BaseModel):
    success: bool
    message: str


class AISettingsUpdateResponse(BaseModel):
    success: bool
    provider: LLMProviderName
    api_key_configured: bool
