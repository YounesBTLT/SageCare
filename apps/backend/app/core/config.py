"""Configuration validée du backend SageCare."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[4]
BACKEND_DIR = PROJECT_ROOT / "apps" / "backend"

# La couche database existante lit os.environ lors de son import. Les mêmes
# fichiers sont donc chargés ici avant l'import de database.session.
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(BACKEND_DIR / ".env", override=False)
load_dotenv(PROJECT_ROOT / "services" / "airflow" / ".env", override=False)


class Settings(BaseSettings):
    """Paramètres de l'API fournis exclusivement par l'environnement."""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "SageCare API"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    environment: str = "development"
    debug: bool = False
    database_url: str = Field(min_length=1, repr=False)
    cors_origins: str = "http://localhost:5173"
    password_min_length: int = Field(default=10, ge=8, le=64)
    jwt_secret_key: SecretStr = Field(min_length=32, repr=False)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=15, gt=0, le=1440)
    refresh_token_expire_days: int = Field(default=7, gt=0, le=90)
    jwt_issuer: str = Field(default="sagecare-api", min_length=1)
    jwt_audience: str = Field(default="sagecare-users", min_length=1)
    attachments_storage_path: Path = PROJECT_ROOT / "storage" / "ticket_attachments"
    max_attachment_size_mb: int = Field(default=15, gt=0, le=100)
    max_attachments_per_ticket: int = Field(default=20, gt=0, le=100)
    allowed_attachment_extensions: str = ".pdf,.png,.jpg,.jpeg,.txt,.log,.csv,.docx,.xlsx"
    allowed_attachment_mime_types: str = "application/pdf,image/png,image/jpeg,text/plain,text/csv,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    rag_enabled: bool = False
    rag_top_k: int = Field(default=5, gt=0, le=20)
    rag_min_score: float = Field(default=0.45, ge=-1.0, le=1.0)
    rag_max_context_chars: int = Field(default=12000, ge=1000, le=50000)
    rag_collection_name: str = Field(default="sage_kb_chunks", min_length=1)
    rag_requests_per_minute: int = Field(default=10, gt=0, le=120)
    embedding_model_name: str = Field(default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", min_length=1)
    embedding_dimension: int = Field(default=384, gt=0)
    chroma_persist_directory: Path = PROJECT_ROOT / "data" / "vector_store" / "chroma"
    rag_manifest_path: Path = PROJECT_ROOT / "data" / "vector_store" / "index_manifest.json"
    llm_provider: str = "openai"
    llm_model: str = "gpt-5.4-mini"
    llm_api_key: SecretStr | None = Field(default=None, repr=False)
    llm_temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    llm_max_tokens: int = Field(default=800, gt=0, le=8000)
    llm_timeout_seconds: float = Field(default=30, gt=0, le=120)
    gemini_api_key: SecretStr | None = Field(default=None, repr=False)
    gemini_model: str = Field(default="gemini-3.6-flash", min_length=1)
    gemini_temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    gemini_max_output_tokens: int = Field(default=1800, gt=0, le=8000)
    gemini_timeout_seconds: float = Field(default=30, gt=0, le=120)
    settings_encryption_key: SecretStr | None = Field(default=None, repr=False)

    @field_validator("jwt_algorithm")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        if value != "HS256":
            raise ValueError("Seul JWT_ALGORITHM=HS256 est autorisé.")
        return value

    @model_validator(mode="after")
    def validate_rag_configuration(self):
        self.llm_provider = self.llm_provider.strip().lower()
        if self.llm_provider not in {"openai", "gemini"}:
            raise ValueError("LLM_PROVIDER doit être openai ou gemini")
        if not self.llm_model.strip():
            raise ValueError("LLM_MODEL ne peut pas être vide")
        if not self.gemini_model.strip():
            raise ValueError("GEMINI_MODEL ne peut pas être vide")
        return self

    @property
    def llm_configured(self) -> bool:
        key = self.gemini_api_key if self.llm_provider == "gemini" else self.llm_api_key
        return bool(key and key.get_secret_value().strip())

    @property
    def cors_origin_list(self) -> list[str]:
        """Accepte une liste JSON ou une liste séparée par des virgules."""
        value = self.cors_origins.strip()
        if not value:
            return []
        if value.startswith("["):
            parsed = json.loads(value)
            if not isinstance(parsed, list) or not all(
                isinstance(origin, str) for origin in parsed
            ):
                raise ValueError("CORS_ORIGINS doit contenir une liste de chaînes")
            return [origin.strip() for origin in parsed if origin.strip()]
        return [origin.strip() for origin in value.split(",") if origin.strip()]

    @property
    def allowed_attachment_extension_set(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_attachment_extensions.split(",") if item.strip()}

    @property
    def allowed_attachment_mime_type_set(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_attachment_mime_types.split(",") if item.strip()}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retourne une instance immuable par processus de la configuration."""
    return Settings()


settings = get_settings()

# Garantit que database.session réutilise exactement la valeur validée.
os.environ.setdefault("DATABASE_URL", settings.database_url)
