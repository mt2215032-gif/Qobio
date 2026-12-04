import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Identity, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at, updated_at, uuid_pk


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(SmallInteger, Identity(always=True), primary_key=True)
    key: Mapped[str] = mapped_column(String(60), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)


class CareerRole(Base):
    __tablename__ = "career_roles"

    id: Mapped[int] = mapped_column(SmallInteger, Identity(always=True), primary_key=True)
    key: Mapped[str] = mapped_column(String(60), nullable=False)
    title_en: Mapped[str] = mapped_column(String(120), nullable=False)
    title_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    summary_ar: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_on: Mapped[date] = mapped_column(Date, nullable=False)


class RoleSkillRequirement(Base):
    __tablename__ = "role_skill_requirements"

    role_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("career_roles.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    importance: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    target_level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    rationale_en: Mapped[str] = mapped_column(Text, nullable=False)
    rationale_ar: Mapped[str] = mapped_column(Text, nullable=False)


class LearningResource(Base):
    __tablename__ = "learning_resources"

    id: Mapped[int] = mapped_column(SmallInteger, Identity(always=True), primary_key=True)
    skill_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    provider: Mapped[str] = mapped_column(String(120), nullable=False)
    language: Mapped[str] = mapped_column(String(2), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)


class CareerProfile(Base):
    __tablename__ = "career_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    education_level: Mapped[str | None] = mapped_column(String(30))
    field_of_study: Mapped[str | None] = mapped_column(String(160))
    target_role_id: Mapped[int | None] = mapped_column(SmallInteger, ForeignKey("career_roles.id", ondelete="SET NULL"))
    experience_summary: Mapped[str | None] = mapped_column(Text)
    interests: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    preferred_industries: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    learning_goals: Mapped[str | None] = mapped_column(Text)
    english_level: Mapped[str | None] = mapped_column(String(20))
    work_preference: Mapped[str | None] = mapped_column(String(20))
    location: Mapped[str | None] = mapped_column(String(120))
    weekly_hours: Mapped[int | None] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class UserSkill(Base):
    __tablename__ = "user_skills"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    updated_at: Mapped[datetime] = updated_at()


class LearningPlan(Base):
    __tablename__ = "learning_plans"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("career_roles.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()


class LearningPlanItem(Base):
    __tablename__ = "learning_plan_items"

    id: Mapped[uuid.UUID] = uuid_pk()
    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("learning_plans.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("skills.id"), nullable=False)
    stage: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    milestone_en: Mapped[str] = mapped_column(Text, nullable=False)
    milestone_ar: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="todo")
    note: Mapped[str | None] = mapped_column(String(1000))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = updated_at()


class SavedOpportunity(Base):
    __tablename__ = "saved_opportunities"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    organization: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    location: Mapped[str | None] = mapped_column(String(160))
    deadline: Mapped[date | None] = mapped_column(Date)
    eligibility: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="saved")
    notes: Mapped[str | None] = mapped_column(Text)
    last_verified_on: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = updated_at()
