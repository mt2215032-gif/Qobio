"""MOCK provider — for automated tests and local UI work without credentials.

It does NOT produce AI output. It returns fixed, clearly marked responses so
the surrounding application (routing, verification, persistence) can be
exercised. Settings refuse LLM_PROVIDER=mock in production, and every
response it produces is labelled "[MOCK]".
"""

import json
from typing import Any

from app.llm.base import Effort, LlmResult


class MockProvider:
    name = "mock"
    model = "mock-provider"

    def __init__(self) -> None:
        # Tests can queue exact responses to simulate specific model behaviour.
        self.queued: list[str] = []
        self.calls: list[dict[str, Any]] = []

    def complete(
        self, *, system: str, user: str, max_tokens: int, effort: Effort, json_schema: dict[str, Any] | None = None
    ) -> LlmResult:
        self.calls.append({"system": system, "user": user, "schema": json_schema})
        if self.queued:
            text = self.queued.pop(0)
        elif json_schema is not None:
            text = json.dumps(_minimal_instance(json_schema))
        else:
            text = "[MOCK] This text comes from the mock AI provider, not a real model."
        return LlmResult(text=text, input_tokens=len(user) // 4, output_tokens=len(text) // 4, model=self.model)


def _minimal_instance(schema: dict[str, Any]) -> Any:
    kind = schema.get("type")
    if "enum" in schema:
        return schema["enum"][0]
    if kind == "object":
        return {k: _minimal_instance(v) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        return []
    if kind == "string":
        return "[MOCK]"
    if kind in ("number", "integer"):
        return 0
    if kind == "boolean":
        return False
    return None
