"""Typed contracts shared by the orchestrator and agents."""

import uuid
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, Field

Intent = Literal[
    "business_analysis",
    "forecasting",
    "what_if",
    "data_quality",
    "customer_analysis",
    "product_associations",
    "reorder_plan",
    "skills_gap",
    "learning_plan",
    "career_guidance",
    "opportunities",
    "cv_help",
    "interview_practice",
    "platform_help",
    "unclear",
]
Module = Literal["business", "career", "platform"]
Locale = Literal["ar", "en"]

INTENT_MODULE: dict[str, Module] = {
    "business_analysis": "business",
    "forecasting": "business",
    "what_if": "business",
    "data_quality": "business",
    "customer_analysis": "business",
    "product_associations": "business",
    "reorder_plan": "business",
    "skills_gap": "career",
    "learning_plan": "career",
    "career_guidance": "career",
    "opportunities": "career",
    "cv_help": "career",
    "interview_practice": "career",
    "platform_help": "platform",
    "unclear": "platform",
}


class RoutingDecision(BaseModel):
    intent: Intent
    method: Literal["rules", "llm", "default"]
    confidence: float = Field(ge=0, le=1)
    matched_terms: list[str] = Field(default_factory=list)
    role_key: str | None = None
    focus: Literal["sales", "profit", "inventory"] | None = None

    @property
    def module(self) -> Module:
        return INTENT_MODULE[self.intent]


class Section(BaseModel):
    """A renderable block of the response. `kind` tells the frontend how."""

    kind: Literal[
        "metrics",
        "chart",
        "table",
        "recommendations",
        "skills_gap",
        "plan",
        "list",
        "limitations",
        "next_steps",
        "sources",
        "options",
    ]
    title: str
    items: list[dict[str, Any]] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)


class Verification(BaseModel):
    status: Literal["deterministic", "verified", "rejected_fallback", "not_applicable"]
    checked_claims: int = 0
    unsupported_claims: list[str] = Field(default_factory=list)
    note: str = ""


class StepTrace(BaseModel):
    step: str
    status: Literal["completed", "skipped", "failed", "timeout"]
    duration_ms: int


class AgentResponse(BaseModel):
    intent: Intent
    module: Module
    status: Literal["completed", "needs_input", "failed"]
    summary: str
    summary_source: Literal["llm", "template"]
    sections: list[Section] = Field(default_factory=list)
    verification: Verification
    steps: list[StepTrace] = Field(default_factory=list)
    workflow_id: uuid.UUID | None = None
    error_code: str | None = None


class NeedsInput(Exception):
    """A step cannot continue without something from the user."""

    def __init__(
        self, code: str, message: str, actions: list[dict[str, Any]] | None = None, options: list[dict[str, Any]] | None = None
    ) -> None:
        super().__init__(code)
        self.code = code
        self.message = message
        self.actions = actions or []
        self.options = options or []


@dataclass
class WorkflowState:
    """Mutable state passed between steps of one workflow run."""

    results: dict[str, Any] = field(default_factory=dict)
    sections: list[Section] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    next_steps: list[dict[str, Any]] = field(default_factory=list)
    summary: str = ""
    summary_source: str = "template"
    verification: Verification = field(default_factory=lambda: Verification(status="not_applicable"))
    facts: dict[str, Any] = field(default_factory=dict)
