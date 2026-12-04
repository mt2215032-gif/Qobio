import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator

EducationLevel = Literal["secondary", "diploma", "undergraduate", "bachelor", "postgraduate", "other"]


def _clean_list(values: list[str]) -> list[str]:
    seen, out = set(), []
    for v in values:
        v = " ".join(v.split())[:80]
        if v and v.lower() not in seen:
            seen.add(v.lower())
            out.append(v)
    return out[:15]


class ProfileIn(BaseModel):
    education_level: EducationLevel | None = None
    field_of_study: str | None = Field(default=None, max_length=160)
    target_role_key: str | None = Field(default=None, max_length=60)
    experience_summary: str | None = Field(default=None, max_length=3000)
    interests: list[str] = Field(default_factory=list, max_length=30)
    preferred_industries: list[str] = Field(default_factory=list, max_length=30)
    learning_goals: str | None = Field(default=None, max_length=2000)
    english_level: Literal["basic", "intermediate", "advanced", "fluent"] | None = None
    work_preference: Literal["onsite", "remote", "hybrid", "any"] | None = None
    location: str | None = Field(default=None, max_length=120)
    weekly_hours: int | None = Field(default=None, ge=1, le=80)

    _lists = field_validator("interests", "preferred_industries")(_clean_list)


class ProfileOut(ProfileIn):
    created_at: datetime
    updated_at: datetime


class SkillLevelsIn(BaseModel):
    levels: dict[str, int] = Field(description="skill key → level 0..3 (0 removes the skill)")

    @field_validator("levels")
    @classmethod
    def _range(cls, v: dict[str, int]) -> dict[str, int]:
        if len(v) > 60:
            raise ValueError("Too many skills.")
        for key, level in v.items():
            if not 0 <= level <= 3:
                raise ValueError(f"Level for {key} must be between 0 and 3.")
        return v


class PlanCreateIn(BaseModel):
    role_key: str | None = Field(default=None, max_length=60)
    replace_active: bool = False


class PlanStatusIn(BaseModel):
    status: Literal["active", "paused", "completed", "archived"]


class PlanItemUpdateIn(BaseModel):
    status: Literal["todo", "in_progress", "done"] | None = None
    note: str | None = Field(default=None, max_length=1000)


OpportunityKind = Literal["job", "internship", "scholarship", "training"]
OpportunityStatus = Literal["saved", "applied", "interviewing", "offer", "rejected", "archived"]


class OpportunityIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    organization: str = Field(min_length=2, max_length=200)
    kind: OpportunityKind
    source_url: HttpUrl
    location: str | None = Field(default=None, max_length=160)
    deadline: date | None = None
    eligibility: str | None = Field(default=None, max_length=3000)
    status: OpportunityStatus = "saved"
    notes: str | None = Field(default=None, max_length=3000)
    last_verified_on: date | None = None

    def to_db(self) -> dict[str, Any]:
        data = self.model_dump()
        data["source_url"] = str(self.source_url)[:1000]
        return data


class OpportunityUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    organization: str | None = Field(default=None, min_length=2, max_length=200)
    kind: OpportunityKind | None = None
    source_url: HttpUrl | None = None
    location: str | None = Field(default=None, max_length=160)
    deadline: date | None = None
    eligibility: str | None = Field(default=None, max_length=3000)
    status: OpportunityStatus | None = None
    notes: str | None = Field(default=None, max_length=3000)
    last_verified_on: date | None = None

    def to_db(self) -> dict[str, Any]:
        data = self.model_dump(exclude_unset=True)
        if "source_url" in data and data["source_url"] is not None:
            data["source_url"] = str(data["source_url"])[:1000]
        return data


class OpportunityOut(BaseModel):
    id: uuid.UUID
    title: str
    organization: str
    kind: OpportunityKind
    source_url: str
    location: str | None
    deadline: date | None
    eligibility: str | None
    status: OpportunityStatus
    notes: str | None
    last_verified_on: date | None
    created_at: datetime
    updated_at: datetime
    is_expired: bool
    days_to_deadline: int | None
