from types import ModuleType, SimpleNamespace
import sys

import pytest
from pydantic import SecretStr

from apps.backend.app.services.gemini_service import GeminiService, GeminiServiceError


class GenerateContentConfig:
    def __init__(self, **values):
        self.__dict__.update(values)


@pytest.fixture(autouse=True)
def fake_google_types(monkeypatch):
    google = ModuleType("google")
    genai = ModuleType("google.genai")
    types = ModuleType("google.genai.types")
    types.GenerateContentConfig = GenerateContentConfig
    genai.types = types
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", types)


def configuration(key="test-only-key"):
    return SimpleNamespace(
        gemini_api_key=SecretStr(key) if key is not None else None,
        gemini_model="gemini-test-model",
        gemini_temperature=0.1,
        gemini_max_output_tokens=1000,
        gemini_timeout_seconds=30,
    )


def client_returning(text="Réponse fiable [S1]"):
    calls = []

    def generate_content(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(text=text)

    return SimpleNamespace(
        models=SimpleNamespace(generate_content=generate_content),
        calls=calls,
    )


def test_uses_configured_model_and_successful_response():
    client = client_returning()
    answer = GeminiService(configuration(), client).generate_answer("Question", "[S1] contexte", "Règles")
    assert answer == "Réponse fiable [S1]"
    assert client.calls[0]["model"] == "gemini-test-model"
    assert client.calls[0]["config"].system_instruction == "Règles"


def test_missing_key_is_controlled(monkeypatch):
    service = GeminiService(configuration(None))
    with pytest.raises(GeminiServiceError) as raised:
        _ = service.client
    assert raised.value.code == "LLM_NOT_CONFIGURED"
    assert raised.value.status_code == 503


def test_empty_response_is_rejected():
    with pytest.raises(GeminiServiceError) as raised:
        GeminiService(configuration(), client_returning(" ")).generate_answer("Question", "Contexte", "Règles")
    assert raised.value.code == "INVALID_LLM_RESPONSE"


@pytest.mark.parametrize(
    ("error", "code", "status"),
    [
        (TimeoutError(), "LLM_TIMEOUT", 503),
        (SimpleNamespace(status_code=429), "LLM_RATE_LIMITED", 429),
        (SimpleNamespace(status_code=401), "LLM_AUTHENTICATION_FAILED", 503),
        (SimpleNamespace(status_code=404), "LLM_MODEL_UNAVAILABLE", 503),
        (SimpleNamespace(status_code=503), "LLM_PROVIDER_OVERLOADED", 503),
    ],
)
def test_provider_errors_are_sanitized(error, code, status):
    class ProviderFailure(Exception):
        pass

    failure = ProviderFailure()
    if isinstance(error, TimeoutError):
        failure = error
    else:
        failure.status_code = error.status_code
    client = SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **_: (_ for _ in ()).throw(failure))
    )
    with pytest.raises(GeminiServiceError) as raised:
        GeminiService(configuration(), client).generate_answer("Question", "Contexte", "Règles")
    assert raised.value.code == code
    assert raised.value.status_code == status
    assert "test-only-key" not in raised.value.message
