import uuid
from datetime import datetime
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.tools.data_analysis.mapping import ROLE_KEYS

Industry = Literal["retail", "food", "wholesale", "services", "ecommerce", "manufacturing", "other"]


class WorkspaceIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    industry: Industry = "retail"
    currency: str = Field(default="EGP", pattern=r"^[A-Z]{3}$")


class WorkspaceUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    industry: Industry | None = None
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")


class WorkspaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    industry: str
    currency: str
    role: str
    created_at: datetime
    dataset_count: int = 0


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    original_filename: str
    file_format: str
    size_bytes: int
    row_count: int
    column_count: int
    status: Literal["needs_mapping", "ready"]
    column_mapping: dict[str, str]
    mapping_confirmed_at: datetime | None
    created_at: datetime


class DatasetDetailOut(DatasetOut):
    quality_report: dict[str, Any]


class PreviewOut(BaseModel):
    columns: list[str]
    rows: list[list[str | None]]
    total_rows: int


class MappingIn(BaseModel):
    mapping: dict[str, str]

    @field_validator("mapping")
    @classmethod
    def _roles(cls, v: dict[str, str]) -> dict[str, str]:
        unknown = set(v) - set(ROLE_KEYS)
        if unknown:
            raise ValueError(f"Unknown roles: {sorted(unknown)}")
        return {k: c for k, c in v.items() if c}


class AnalysisRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    dataset_id: uuid.UUID
    kind: str
    status: str
    parameters: dict[str, Any]
    result: dict[str, Any] | None
    error_code: str | None
    created_at: datetime
    duration_ms: int


class AnalysisRunSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    kind: str
    status: str
    created_at: datetime


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_run_id: uuid.UUID
    code: str
    title_en: str
    title_ar: str
    body_en: str
    body_ar: str
    evidence: dict[str, Any]
    status: Literal["proposed", "accepted", "rejected", "modified"]
    owner_note: str | None
    decided_at: datetime | None
    created_at: datetime


class RecommendationDecisionIn(BaseModel):
    status: Literal["accepted", "rejected", "modified", "proposed"]
    owner_note: str | None = Field(default=None, max_length=2000)


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
