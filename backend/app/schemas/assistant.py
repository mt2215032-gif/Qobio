import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agents.contracts import AgentResponse


class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: uuid.UUID | None = None
    locale: Literal["ar", "en"] | None = Field(default=None, description="Defaults to the user's preferred locale.")
    workspace_id: uuid.UUID | None = Field(default=None, description="Business workspace to use (membership is checked).")
    role_key: str | None = Field(default=None, max_length=60, description="Target role chosen from an options list.")


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    payload: dict[str, Any] | None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    workspace_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class ConversationDetailOut(ConversationOut):
    messages: list[MessageOut]


class AssistantReply(BaseModel):
    conversation: ConversationOut
    user_message: MessageOut
    assistant_message: MessageOut
    response: AgentResponse


class WorkflowOut(BaseModel):
    id: uuid.UUID
    intent: str
    routing_method: str
    status: str
    error_code: str | None
    started_at: datetime
    finished_at: datetime | None
    events: list[dict[str, Any]]
