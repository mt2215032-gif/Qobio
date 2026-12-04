"""Provider-independent LLM interface.

The rest of the application talks to `LlmService` (app/llm/service.py),
never to a vendor SDK. A provider only has to implement `complete`.
"""

from dataclasses import dataclass
from typing import Any, Literal, Protocol

Effort = Literal["low", "medium", "high"]


@dataclass
class LlmResult:
    text: str
    input_tokens: int
    output_tokens: int
    model: str


class LlmError(Exception):
    """A provider call failed. `code` is stable and safe to show/log."""

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code


class LlmNotConfigured(LlmError):
    def __init__(self) -> None:
        super().__init__(
            "llm_not_configured", "No AI provider is configured. Set LLM_PROVIDER=anthropic and provide credentials."
        )


class LlmProvider(Protocol):
    name: str
    model: str

    def complete(
        self, *, system: str, user: str, max_tokens: int, effort: Effort, json_schema: dict[str, Any] | None = None
    ) -> LlmResult: ...
