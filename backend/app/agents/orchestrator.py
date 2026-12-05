"""Main orchestrator.

For each request it:
  1. classifies intent (rules first, LLM only if ambiguous),
  2. plans the smallest workflow for that intent (LLM steps are dropped
     when no provider is configured),
  3. runs steps in order with limits: maximum step count, a total deadline
     checked between steps, and a per-step time budget,
  4. stops early and asks the user when a step needs input,
  5. records every step (name, status, duration) without content,
  6. returns one structured AgentResponse.

Steps run in-process and are not pre-empted: their duration is bounded by
upload size limits and by the LLM client's own timeout. A step that runs
over its budget is marked `timeout` and the workflow stops.
"""

import logging
import time
import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.agents import business_agents, career_agents, intelligence_agents
from app.agents.contracts import AgentResponse, NeedsInput, RoutingDecision, Section, StepTrace
from app.agents.intent import classify
from app.agents.runtime import AgentContext, Step
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import log_event
from app.core.metrics import metrics
from app.llm.service import LlmService
from app.models import AgentWorkflow, Conversation, User, WorkflowEvent

logger = logging.getLogger("qubico.orchestrator")

WORKFLOWS: dict[str, list[Step]] = {
    **business_agents.WORKFLOWS,
    **intelligence_agents.WORKFLOWS,
    **career_agents.WORKFLOWS,
}


def plan(routing: RoutingDecision, llm_available: bool) -> list[Step]:
    """Planning agent: the smallest set of steps for this intent."""
    steps = WORKFLOWS[routing.intent]
    return [s for s in steps if llm_available or not s.requires_llm]


class Orchestrator:
    def __init__(self, db: Session, user: User, llm: LlmService | None = None) -> None:
        self.db = db
        self.user = user
        self.settings = get_settings()
        self.llm = llm or LlmService(db, user.id)

    def handle(
        self,
        text: str,
        locale: str,
        conversation: Conversation | None = None,
        workspace_id: uuid.UUID | None = None,
        routing: RoutingDecision | None = None,
    ) -> AgentResponse:
        started = time.perf_counter()
        workflow = AgentWorkflow(
            user_id=self.user.id,
            conversation_id=conversation.id if conversation else None,
            intent="unclear",
            routing_method="default",
            status="running",
        )
        self.db.add(workflow)
        self.db.flush()
        self.llm.workflow_id = workflow.id
        traces: list[StepTrace] = []

        t0 = time.perf_counter()
        routing = routing or classify(text, self.llm)
        workflow.intent, workflow.routing_method = routing.intent, routing.method
        traces.append(
            self._record(
                workflow,
                "classify_intent",
                "completed",
                t0,
                {"intent": routing.intent, "method": routing.method, "confidence": routing.confidence},
            )
        )
        self.db.commit()

        ctx = AgentContext(
            db=self.db,
            user=self.user,
            locale=locale,
            text=text,
            routing=routing,
            llm=self.llm,
            conversation=conversation,
            requested_workspace_id=workspace_id,
        )
        steps = plan(routing, self.llm.available)
        status, error_code = "completed", None
        deadline = started + self.settings.workflow_total_timeout_seconds

        for index, step in enumerate(steps):
            if index >= self.settings.workflow_max_steps:
                status, error_code = "failed", "workflow_step_limit"
                break
            if time.perf_counter() > deadline:
                status, error_code = "failed", "workflow_timeout"
                traces.append(self._record(workflow, step.name, "skipped", time.perf_counter(), {"reason": "deadline"}))
                break
            t0 = time.perf_counter()
            try:
                step.run(ctx)
            except NeedsInput as need:
                traces.append(self._record(workflow, step.name, "completed", t0, {"needs_input": need.code}))
                status, error_code = "needs_input", need.code
                ctx.state.summary = need.message
                if need.options:
                    ctx.state.sections.append(Section(kind="options", title=ctx.tr("t_options"), items=need.options))
                ctx.state.next_steps = need.actions
                break
            except AppError as exc:
                self.db.rollback()
                traces.append(self._record(workflow, step.name, "failed", t0, {"error": exc.code}))
                status, error_code = "failed", exc.code
                ctx.state.summary = ctx.tr("failed", step=step.name)
                break
            except Exception:  # noqa: BLE001 - any step failure is reported, never hidden
                self.db.rollback()
                logger.exception("workflow step failed", extra={"fields": {"step": step.name, "workflow_id": str(workflow.id)}})
                traces.append(self._record(workflow, step.name, "failed", t0, {"error": "step_error"}))
                status, error_code = "failed", "step_error"
                ctx.state.summary = ctx.tr("failed", step=step.name)
                break
            elapsed = time.perf_counter() - t0
            if elapsed > self.settings.workflow_step_timeout_seconds:
                traces.append(self._record(workflow, step.name, "timeout", t0, {}))
                status, error_code = "failed", "step_timeout"
                ctx.state.summary = ctx.tr("timeout")
                break
            traces.append(self._record(workflow, step.name, "completed", t0, {}))

        if status == "failed":
            # A failed run never shows partial findings as if they were complete.
            ctx.state.sections, ctx.state.limitations = [], []
            ctx.state.summary_source = "template"
        if ctx.state.limitations:
            ctx.state.sections.append(
                Section(
                    kind="limitations",
                    title=ctx.tr("t_limits"),
                    items=[{"text": x} for x in dict.fromkeys(ctx.state.limitations)],
                )
            )
        if ctx.state.next_steps:
            ctx.state.sections.append(Section(kind="next_steps", title=ctx.tr("t_next"), items=ctx.state.next_steps))

        workflow.status = status
        workflow.error_code = error_code
        workflow.finished_at = datetime.now(UTC)
        self.db.commit()
        duration_ms = int((time.perf_counter() - started) * 1000)
        metrics.incr(f"workflow.{routing.intent}.{status}")
        log_event(
            logger,
            "workflow_finished",
            workflow_id=str(workflow.id),
            intent=routing.intent,
            routing=routing.method,
            status=status,
            error=error_code,
            duration_ms=duration_ms,
            steps=len(traces),
        )
        return AgentResponse(
            intent=routing.intent,
            module=routing.module,
            status=status,
            summary=ctx.state.summary,
            summary_source=ctx.state.summary_source,
            sections=ctx.state.sections,
            verification=ctx.state.verification,
            steps=traces,
            workflow_id=workflow.id,
            error_code=error_code,
        )

    def _record(self, workflow: AgentWorkflow, step: str, status: str, t0: float, detail: dict) -> StepTrace:
        duration = int((time.perf_counter() - t0) * 1000)
        self.db.add(WorkflowEvent(workflow_id=workflow.id, step=step, status=status, duration_ms=duration, detail=detail))
        self.db.commit()  # persisted immediately so a later rollback cannot erase the trace
        return StepTrace(step=step, status=status, duration_ms=duration)
