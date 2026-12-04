"""AI assistant endpoints: send a request, conversation history, workflow status."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.agents.contracts import RoutingDecision
from app.agents.intent import classify_by_rules, detect_role
from app.agents.orchestrator import Orchestrator
from app.api.deps import current_user, require_workspace
from app.core.config import get_settings
from app.core.errors import NotFound
from app.core.ratelimit import rate_limiter
from app.database import get_db
from app.llm.factory import provider_status
from app.models import AgentWorkflow, CareerRole, Conversation, Message, User, WorkflowEvent
from app.schemas.assistant import AssistantReply, AssistantRequest, ConversationDetailOut, ConversationOut, WorkflowOut
from app.schemas.business import Page

router = APIRouter(prefix="/assistant", tags=["assistant"])


def _owned_conversation(db: Session, user: User, conversation_id: uuid.UUID) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != user.id:
        raise NotFound("Conversation not found.", code="conversation_not_found")
    return conv


def _follow_up_routing(db: Session, conv: Conversation, body: AssistantRequest) -> RoutingDecision | None:
    """Continues the previous request when the last workflow was waiting for
    input and the new message does not clearly start a different request."""
    last = db.scalar(
        select(AgentWorkflow).where(AgentWorkflow.conversation_id == conv.id).order_by(AgentWorkflow.started_at.desc()).limit(1)
    )
    if last is None or last.status != "needs_input" or classify_by_rules(body.message) is not None:
        return None
    role_key = body.role_key or detect_role(body.message)
    return RoutingDecision(intent=last.intent, method="rules", confidence=0.6, matched_terms=["follow_up"], role_key=role_key)


@router.get("/capabilities", summary="What the assistant can use right now")
def capabilities(_: User = Depends(current_user)) -> dict:
    return {
        "ai_provider": provider_status(),
        "web_search": {"available": False, "note": "No search provider is configured; opportunities are tracked manually."},
    }


@router.post(
    "/messages",
    response_model=AssistantReply,
    status_code=status.HTTP_201_CREATED,
    description="Send a request to the Qubico assistant. Starts a new conversation when "
    "`conversation_id` is omitted. The response is structured (sections, verification, "
    "steps) and is also stored in the conversation.",
)
def send_message(body: AssistantRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rate_limiter.check(f"assistant:{user.id}", get_settings().rate_limit_assistant_per_minute)
    locale = body.locale or user.preferred_locale
    if body.workspace_id is not None:
        require_workspace(db, user, body.workspace_id)
    if body.conversation_id:
        conv = _owned_conversation(db, user, body.conversation_id)
    else:
        title = " ".join(body.message.split())[:80]
        conv = Conversation(user_id=user.id, title=title, workspace_id=body.workspace_id)
        db.add(conv)
        db.flush()
    if body.workspace_id is not None:
        conv.workspace_id = body.workspace_id

    user_msg = Message(conversation_id=conv.id, role="user", content=body.message)
    db.add(user_msg)
    db.commit()

    routing = _follow_up_routing(db, conv, body) if body.conversation_id else None
    if routing is None and body.role_key:
        decision = classify_by_rules(body.message)
        if decision:
            routing = decision.model_copy(update={"role_key": body.role_key})
    if routing and routing.role_key and not db.scalar(select(CareerRole.id).where(CareerRole.key == routing.role_key)):
        routing = routing.model_copy(update={"role_key": None})

    response = Orchestrator(db, user).handle(
        body.message, locale, conversation=conv, workspace_id=body.workspace_id, routing=routing
    )
    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=response.summary,
        payload=response.model_dump(mode="json"),
        workflow_id=response.workflow_id,
    )
    db.add(assistant_msg)
    conv.updated_at = func.now()
    db.commit()
    db.refresh(conv)
    return AssistantReply(
        conversation=ConversationOut.model_validate(conv),
        user_message=user_msg,
        assistant_message=assistant_msg,
        response=response,
    )


@router.get("/conversations", response_model=Page[ConversationOut])
def conversations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    base = select(Conversation).where(Conversation.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    items = list(db.scalars(base.order_by(Conversation.updated_at.desc()).limit(limit).offset(offset)))
    return Page[ConversationOut](items=items, total=total, limit=limit, offset=offset)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailOut)
def conversation(conversation_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    conv = _owned_conversation(db, user, conversation_id)
    messages = list(db.scalars(select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at)))
    return ConversationDetailOut(**ConversationOut.model_validate(conv).model_dump(), messages=messages)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_owned_conversation(db, user, conversation_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/conversations", status_code=status.HTTP_204_NO_CONTENT, description="Deletes all of your conversations.")
def delete_all(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(delete(Conversation).where(Conversation.user_id == user.id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/workflows/{workflow_id}", response_model=WorkflowOut, description="Step-level status of one request.")
def workflow(workflow_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    wf = db.get(AgentWorkflow, workflow_id)
    if wf is None or wf.user_id != user.id:
        raise NotFound("Workflow not found.", code="workflow_not_found")
    events = db.scalars(select(WorkflowEvent).where(WorkflowEvent.workflow_id == wf.id).order_by(WorkflowEvent.id))
    return WorkflowOut(
        id=wf.id,
        intent=wf.intent,
        routing_method=wf.routing_method,
        status=wf.status,
        error_code=wf.error_code,
        started_at=wf.started_at,
        finished_at=wf.finished_at,
        events=[{"step": e.step, "status": e.status, "duration_ms": e.duration_ms, "detail": e.detail} for e in events],
    )
