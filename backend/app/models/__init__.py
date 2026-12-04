"""ORM models. These mirror db/sql/001_schema.sql, which is authoritative.

tests/test_schema_matches_models.py checks every table and column here
against the live database built from the SQL files.
"""

from app.models.assistant import AgentWorkflow, Conversation, LlmUsage, Message, WorkflowEvent
from app.models.audit import AuditEvent
from app.models.base import Base
from app.models.business import (
    AnalysisRun,
    BusinessMembership,
    BusinessWorkspace,
    DatasetColumn,
    Recommendation,
    UploadedDataset,
)
from app.models.career import (
    CareerProfile,
    CareerRole,
    LearningPlan,
    LearningPlanItem,
    LearningResource,
    RoleSkillRequirement,
    SavedOpportunity,
    Skill,
    UserSkill,
)
from app.models.identity import PasswordResetToken, User, UserSession

__all__ = [
    "Base",
    "User",
    "UserSession",
    "PasswordResetToken",
    "Conversation",
    "Message",
    "AgentWorkflow",
    "WorkflowEvent",
    "LlmUsage",
    "Skill",
    "CareerRole",
    "RoleSkillRequirement",
    "LearningResource",
    "CareerProfile",
    "UserSkill",
    "LearningPlan",
    "LearningPlanItem",
    "SavedOpportunity",
    "BusinessWorkspace",
    "BusinessMembership",
    "UploadedDataset",
    "DatasetColumn",
    "AnalysisRun",
    "Recommendation",
    "AuditEvent",
]
