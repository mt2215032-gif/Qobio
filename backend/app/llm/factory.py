"""Creates the configured provider once per process."""

import os
from functools import lru_cache

from app.core.config import get_settings
from app.llm.base import LlmProvider


@lru_cache
def get_provider() -> LlmProvider | None:
    settings = get_settings()
    if settings.llm_provider == "anthropic":
        from app.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            settings.anthropic_model, settings.llm_timeout_seconds, settings.llm_max_retries, settings.llm_refusal_fallback
        )
    if settings.llm_provider == "mock":
        from app.llm.mock_provider import MockProvider

        return MockProvider()
    return None


def provider_status() -> dict:
    """Configuration status for the readiness endpoint and the UI. No secrets."""
    settings = get_settings()
    if settings.llm_provider == "none":
        return {"provider": "none", "available": False}
    status = {
        "provider": settings.llm_provider,
        "available": True,
        "model": settings.anthropic_model if settings.llm_provider == "anthropic" else "mock-provider",
    }
    if settings.llm_provider == "anthropic":
        status["credentials_source"] = (
            "environment"
            if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
            else "sdk_default_profile"
        )
    if settings.llm_provider == "mock":
        status["note"] = "Mock provider: responses are placeholders, not AI output."
    return status
