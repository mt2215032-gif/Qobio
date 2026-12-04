"""Anthropic (Claude) provider."""

from typing import Any

import anthropic

from app.llm.base import Effort, LlmError, LlmResult

_FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str, timeout: float, max_retries: int, refusal_fallback: bool) -> None:
        self.model = model
        self.refusal_fallback = refusal_fallback
        # Credentials resolve from the environment (ANTHROPIC_API_KEY, or a
        # profile created with `ant auth login`); nothing is hard-coded.
        self._client = anthropic.Anthropic(timeout=timeout, max_retries=max_retries)

    def complete(
        self, *, system: str, user: str, max_tokens: int, effort: Effort, json_schema: dict[str, Any] | None = None
    ) -> LlmResult:
        output_config: dict[str, Any] = {"effort": effort}
        if json_schema is not None:
            output_config["format"] = {"type": "json_schema", "schema": json_schema}
        kwargs: dict[str, Any] = {}
        if self.refusal_fallback:
            # On a safety decline the API re-runs the request on a fallback model.
            kwargs.update(betas=[_FALLBACK_BETA], fallbacks="default")
        try:
            response = self._client.beta.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config=output_config,
                **kwargs,
            )
        except anthropic.AuthenticationError as exc:
            raise LlmError("llm_auth_failed", "The AI provider rejected the credentials.") from exc
        except anthropic.RateLimitError as exc:
            raise LlmError("llm_rate_limited", "The AI provider is rate limiting requests.") from exc
        except anthropic.APITimeoutError as exc:
            raise LlmError("llm_timeout", "The AI provider did not respond in time.") from exc
        except anthropic.APIStatusError as exc:
            raise LlmError("llm_provider_error", f"AI provider error ({exc.status_code}).") from exc
        except anthropic.APIConnectionError as exc:
            raise LlmError("llm_unreachable", "Could not reach the AI provider.") from exc
        except anthropic.AnthropicError as exc:  # e.g. missing credentials
            raise LlmError("llm_provider_error", "The AI provider is not usable with the current configuration.") from exc

        if response.stop_reason == "refusal":
            raise LlmError("llm_refused", "The AI provider declined this request.")
        if response.stop_reason == "max_tokens":
            raise LlmError("llm_truncated", "The AI response was cut off.")
        text = "".join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise LlmError("llm_empty", "The AI provider returned no text.")
        return LlmResult(
            text=text, input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens, model=response.model
        )
