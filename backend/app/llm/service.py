"""LlmService: quota, usage accounting and structured-output validation."""

import json
import logging
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import log_event
from app.core.metrics import metrics
from app.llm.base import Effort, LlmError, LlmNotConfigured, LlmProvider
from app.llm.factory import get_provider
from app.models import LlmUsage

logger = logging.getLogger("qubico.llm")
T = TypeVar("T", bound=BaseModel)


class LlmService:
    def __init__(
        self, db: Session, user_id: uuid.UUID | None, workflow_id: uuid.UUID | None = None, provider: LlmProvider | None = None
    ) -> None:
        self.db = db
        self.user_id = user_id
        self.workflow_id = workflow_id
        self.provider = provider or get_provider()

    @property
    def available(self) -> bool:
        return self.provider is not None

    def _check_quota(self) -> None:
        limit = get_settings().llm_daily_calls_per_user
        if self.user_id is None:
            return
        since = datetime.now(UTC) - timedelta(days=1)
        used = self.db.scalar(
            select(func.count()).select_from(LlmUsage).where(LlmUsage.user_id == self.user_id, LlmUsage.created_at >= since)
        )
        if used >= limit:
            raise LlmError("llm_quota_exceeded", "Daily AI usage limit reached.")

    def _call(self, purpose: str, system: str, user: str, max_tokens: int, effort: Effort, schema: dict | None) -> str:
        if self.provider is None:
            raise LlmNotConfigured()
        self._check_quota()
        started = time.perf_counter()
        usage = LlmUsage(
            user_id=self.user_id,
            workflow_id=self.workflow_id,
            provider=self.provider.name,
            model=self.provider.model,
            purpose=purpose,
            succeeded=False,
        )
        try:
            result = self.provider.complete(system=system, user=user, max_tokens=max_tokens, effort=effort, json_schema=schema)
            usage.succeeded = True
            usage.model = result.model[:80]
            usage.input_tokens = result.input_tokens
            usage.output_tokens = result.output_tokens
            return result.text
        except LlmError as exc:
            usage.error_type = exc.code
            metrics.incr(f"llm_error.{exc.code}")
            raise
        finally:
            usage.latency_ms = int((time.perf_counter() - started) * 1000)
            self.db.add(usage)
            self.db.commit()
            log_event(
                logger,
                "llm_call",
                purpose=purpose,
                provider=usage.provider,
                ok=usage.succeeded,
                latency_ms=usage.latency_ms,
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                error=usage.error_type,
            )

    def text(self, purpose: str, *, system: str, user: str, max_tokens: int = 2000, effort: Effort = "low") -> str:
        return self._call(purpose, system, user, max_tokens, effort, None)

    def structured(
        self, purpose: str, model: type[T], *, system: str, user: str, max_tokens: int = 1000, effort: Effort = "low"
    ) -> T:
        schema = model.model_json_schema()
        schema["additionalProperties"] = False
        raw = self._call(purpose, system, user, max_tokens, effort, schema)
        try:
            return model.model_validate(json.loads(raw))
        except (json.JSONDecodeError, ValidationError) as exc:
            metrics.incr("llm_error.invalid_structured_output")
            raise LlmError("llm_invalid_output", "The AI response did not match the expected format.") from exc
