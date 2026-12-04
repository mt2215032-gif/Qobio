"""Career service: profile, self-assessed skills, gap analysis, plans, opportunities.

The gap analysis compares the user's SELF-REPORTED skill levels with the
curated role requirements. It is a planning aid, not a validated
assessment, and every response says so (`method_note`).
"""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError, Conflict, NotFound
from app.models import (
    CareerProfile,
    CareerRole,
    LearningPlan,
    LearningPlanItem,
    LearningResource,
    RoleSkillRequirement,
    SavedOpportunity,
    Skill,
    User,
    UserSkill,
)

METHOD_NOTE = {
    "en": "Based on the skill levels you reported and Qubico's curated list of skills that entry-level postings for "
    "this role commonly ask for. It is a planning aid, not a validated assessment.",
    "ar": "التحليل مبني على مستوى المهارات اللي إنت حددته، وعلى قائمة Qubico للمهارات اللي إعلانات الوظايف للمبتدئين "
    "في الدور ده بتطلبها عادةً. ده أداة للتخطيط، مش اختبار معتمد.",
}

LEVEL_NAMES = {0: ("none", "مفيش"), 1: ("basic", "مبتدئ"), 2: ("working", "متوسط"), 3: ("strong", "قوي")}

MILESTONES = {
    1: (
        "Finish an introductory tutorial for {skill} and solve at least 10 practice exercises.",
        "خلّص شرح تمهيدي في {skill} وحل 10 تمارين على الأقل.",
    ),
    2: (
        "Use {skill} in a small project you can show (portfolio, GitHub or a written case study).",
        "استخدم {skill} في مشروع صغير تقدر تعرضه (بورتفوليو، GitHub أو دراسة حالة مكتوبة).",
    ),
    3: (
        "Build a complete portfolio project that relies on {skill} and be ready to explain your decisions in an interview.",
        "اعمل مشروع كامل معتمد على {skill} وكون جاهز تشرح قراراتك فيه في الإنترفيو.",
    ),
}


# --------------------------------------------------------------- reference


def get_role(db: Session, key: str) -> CareerRole:
    role = db.scalar(select(CareerRole).where(CareerRole.key == key))
    if role is None:
        raise NotFound("Career role not found.", code="role_not_found")
    return role


def list_roles(db: Session) -> list[dict[str, Any]]:
    counts = dict(db.execute(select(RoleSkillRequirement.role_id, func.count()).group_by(RoleSkillRequirement.role_id)).all())
    return [
        {
            "key": r.key,
            "title_en": r.title_en,
            "title_ar": r.title_ar,
            "summary_en": r.summary_en,
            "summary_ar": r.summary_ar,
            "reviewed_on": r.reviewed_on,
            "skill_count": counts.get(r.id, 0),
        }
        for r in db.scalars(select(CareerRole).order_by(CareerRole.id))
    ]


def list_skills(db: Session) -> list[Skill]:
    return list(db.scalars(select(Skill).order_by(Skill.category, Skill.id)))


def resources_by_skill(db: Session, skill_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    out: dict[int, list[dict[str, Any]]] = {}
    for r in db.scalars(select(LearningResource).where(LearningResource.skill_id.in_(skill_ids)).order_by(LearningResource.id)):
        out.setdefault(r.skill_id, []).append(
            {"title": r.title, "url": r.url, "provider": r.provider, "language": r.language, "kind": r.kind}
        )
    return out


def role_detail(db: Session, key: str) -> dict[str, Any]:
    role = get_role(db, key)
    rows = db.execute(
        select(RoleSkillRequirement, Skill)
        .join(Skill, Skill.id == RoleSkillRequirement.skill_id)
        .where(RoleSkillRequirement.role_id == role.id)
        .order_by(RoleSkillRequirement.importance.desc(), Skill.id)
    ).all()
    resources = resources_by_skill(db, [s.id for _, s in rows])
    return {
        "key": role.key,
        "title_en": role.title_en,
        "title_ar": role.title_ar,
        "summary_en": role.summary_en,
        "summary_ar": role.summary_ar,
        "reviewed_on": role.reviewed_on,
        "requirements": [
            {
                "skill_key": s.key,
                "name_en": s.name_en,
                "name_ar": s.name_ar,
                "importance": req.importance,
                "target_level": req.target_level,
                "rationale_en": req.rationale_en,
                "rationale_ar": req.rationale_ar,
                "resources": resources.get(s.id, []),
            }
            for req, s in rows
        ],
    }


# ----------------------------------------------------------------- profile


def get_profile(db: Session, user: User) -> dict[str, Any] | None:
    profile = db.get(CareerProfile, user.id)
    if profile is None:
        return None
    role_key = (
        db.scalar(select(CareerRole.key).where(CareerRole.id == profile.target_role_id)) if profile.target_role_id else None
    )
    data = {c.key: getattr(profile, c.key) for c in profile.__mapper__.column_attrs if c.key not in ("user_id", "target_role_id")}
    data["target_role_key"] = role_key
    return data


def upsert_profile(db: Session, user: User, values: dict[str, Any]) -> dict[str, Any]:
    profile = db.get(CareerProfile, user.id) or CareerProfile(user_id=user.id)
    role_key = values.pop("target_role_key", None)
    profile.target_role_id = get_role(db, role_key).id if role_key else None
    for field, value in values.items():
        setattr(profile, field, value)
    db.add(profile)
    db.commit()
    return get_profile(db, user)


def get_user_skills(db: Session, user: User) -> list[dict[str, Any]]:
    rows = db.execute(
        select(UserSkill, Skill)
        .join(Skill, Skill.id == UserSkill.skill_id)
        .where(UserSkill.user_id == user.id)
        .order_by(Skill.id)
    ).all()
    return [{"skill_key": s.key, "name_en": s.name_en, "name_ar": s.name_ar, "level": us.level} for us, s in rows]


def set_user_skills(db: Session, user: User, levels: dict[str, int]) -> list[dict[str, Any]]:
    skills = {s.key: s.id for s in db.scalars(select(Skill).where(Skill.key.in_(list(levels))))}
    unknown = sorted(set(levels) - set(skills))
    if unknown:
        raise AppError("Unknown skills.", code="unknown_skills", status_code=422, details={"skills": unknown})
    db.execute(delete(UserSkill).where(UserSkill.user_id == user.id))
    for key, level in levels.items():
        if level > 0:
            db.add(UserSkill(user_id=user.id, skill_id=skills[key], level=level))
    db.commit()
    return get_user_skills(db, user)


# -------------------------------------------------------------------- gap


def skills_gap(db: Session, user: User, role_key: str | None) -> dict[str, Any]:
    if role_key is None:
        profile = db.get(CareerProfile, user.id)
        if profile is None or profile.target_role_id is None:
            raise AppError("Choose a target role first.", code="target_role_required", status_code=409)
        role = db.get(CareerRole, profile.target_role_id)
    else:
        role = get_role(db, role_key)

    levels = dict(db.execute(select(UserSkill.skill_id, UserSkill.level).where(UserSkill.user_id == user.id)).all())
    rows = db.execute(
        select(RoleSkillRequirement, Skill)
        .join(Skill, Skill.id == RoleSkillRequirement.skill_id)
        .where(RoleSkillRequirement.role_id == role.id)
    ).all()
    resources = resources_by_skill(db, [s.id for _, s in rows])
    items, weighted_have, weighted_need = [], 0, 0
    for req, skill in rows:
        current = levels.get(skill.id, 0)
        gap = max(0, req.target_level - current)
        weighted_have += min(current, req.target_level) * req.importance
        weighted_need += req.target_level * req.importance
        items.append(
            {
                "skill_key": skill.key,
                "name_en": skill.name_en,
                "name_ar": skill.name_ar,
                "importance": req.importance,
                "target_level": req.target_level,
                "current_level": current,
                "gap": gap,
                "priority": req.importance * gap,
                "status": "met" if gap == 0 else ("partial" if current > 0 else "missing"),
                "rationale_en": req.rationale_en,
                "rationale_ar": req.rationale_ar,
                "resources": resources.get(skill.id, []),
            }
        )
    items.sort(key=lambda i: (-i["priority"], -i["importance"], i["skill_key"]))
    return {
        "role": {"key": role.key, "title_en": role.title_en, "title_ar": role.title_ar, "reviewed_on": role.reviewed_on},
        "readiness_pct": round(100 * weighted_have / weighted_need, 1) if weighted_need else 0.0,
        "readiness_formula": "Σ min(your level, target) × importance ÷ Σ target × importance",
        "counts": {s: sum(1 for i in items if i["status"] == s) for s in ("met", "partial", "missing")},
        "skills": items,
        "self_reported_skill_count": len(levels),
        "method_note": METHOD_NOTE,
    }


def _stage(item: dict[str, Any]) -> int:
    if item["importance"] == 3 and item["current_level"] == 0:
        return 1
    if item["importance"] >= 2:
        return 2
    return 3


# ------------------------------------------------------------------- plans


def create_plan(db: Session, user: User, role_key: str | None, replace_active: bool) -> LearningPlan:
    gap = skills_gap(db, user, role_key)
    todo = [i for i in gap["skills"] if i["gap"] > 0]
    if not todo:
        raise AppError("You already meet every listed requirement for this role.", code="no_gaps", status_code=409)
    active = db.scalar(select(LearningPlan).where(LearningPlan.user_id == user.id, LearningPlan.status == "active"))
    if active and not replace_active:
        raise Conflict("You already have an active plan.", code="active_plan_exists", details={"plan_id": str(active.id)})
    if active:
        active.status = "archived"
        db.flush()
    role = get_role(db, gap["role"]["key"])
    plan = LearningPlan(user_id=user.id, role_id=role.id, title=f"{role.title_en} plan")
    db.add(plan)
    db.flush()
    skill_ids = dict(db.execute(select(Skill.key, Skill.id)).all())
    ordered = sorted(todo, key=lambda i: (_stage(i), -i["priority"]))
    positions: dict[int, int] = {}
    for item in ordered:
        stage = _stage(item)
        target = item["target_level"]
        en, ar = MILESTONES[target]
        db.add(
            LearningPlanItem(
                plan_id=plan.id,
                skill_id=skill_ids[item["skill_key"]],
                stage=stage,
                position=positions.get(stage, 0),
                milestone_en=en.format(skill=item["name_en"]),
                milestone_ar=ar.format(skill=item["name_ar"]),
            )
        )
        positions[stage] = positions.get(stage, 0) + 1
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("You already have an active plan.", code="active_plan_exists") from None
    return plan


def _owned_plan(db: Session, user: User, plan_id: uuid.UUID) -> LearningPlan:
    plan = db.get(LearningPlan, plan_id)
    if plan is None or plan.user_id != user.id:
        raise NotFound("Plan not found.", code="plan_not_found")
    return plan


def plan_detail(db: Session, user: User, plan_id: uuid.UUID) -> dict[str, Any]:
    plan = _owned_plan(db, user, plan_id)
    role = db.get(CareerRole, plan.role_id)
    rows = db.execute(
        select(LearningPlanItem, Skill)
        .join(Skill, Skill.id == LearningPlanItem.skill_id)
        .where(LearningPlanItem.plan_id == plan.id)
        .order_by(LearningPlanItem.stage, LearningPlanItem.position)
    ).all()
    resources = resources_by_skill(db, [s.id for _, s in rows])
    items = [
        {
            "id": it.id,
            "skill_key": s.key,
            "name_en": s.name_en,
            "name_ar": s.name_ar,
            "stage": it.stage,
            "position": it.position,
            "milestone_en": it.milestone_en,
            "milestone_ar": it.milestone_ar,
            "status": it.status,
            "note": it.note,
            "completed_at": it.completed_at,
            "resources": resources.get(s.id, []),
        }
        for it, s in rows
    ]
    done = sum(1 for i in items if i["status"] == "done")
    return {
        "id": plan.id,
        "title": plan.title,
        "status": plan.status,
        "created_at": plan.created_at,
        "updated_at": plan.updated_at,
        "role": {"key": role.key, "title_en": role.title_en, "title_ar": role.title_ar},
        "progress": {"done": done, "total": len(items), "pct": round(100 * done / len(items), 1) if items else 0.0},
        "items": items,
    }


def list_plans(db: Session, user: User) -> list[dict[str, Any]]:
    plans = db.scalars(select(LearningPlan).where(LearningPlan.user_id == user.id).order_by(LearningPlan.created_at.desc()))
    return [plan_detail(db, user, p.id) for p in plans]


def active_plan(db: Session, user: User) -> dict[str, Any] | None:
    plan = db.scalar(
        select(LearningPlan)
        .where(LearningPlan.user_id == user.id, LearningPlan.status.in_(("active", "paused")))
        .order_by(LearningPlan.status, LearningPlan.created_at.desc())
        .limit(1)
    )
    return plan_detail(db, user, plan.id) if plan else None


def set_plan_status(db: Session, user: User, plan_id: uuid.UUID, status: str) -> dict[str, Any]:
    plan = _owned_plan(db, user, plan_id)
    plan.status = status
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Only one plan can be active at a time.", code="active_plan_exists") from None
    return plan_detail(db, user, plan.id)


def update_item(db: Session, user: User, item_id: uuid.UUID, status: str | None, note: str | None) -> dict[str, Any]:
    item = db.get(LearningPlanItem, item_id)
    if item is None or _owned_plan_or_none(db, user, item.plan_id) is None:
        raise NotFound("Plan item not found.", code="plan_item_not_found")
    if status is not None:
        item.status = status
        item.completed_at = datetime.now(UTC) if status == "done" else None
    if note is not None:
        item.note = note or None
    db.commit()
    return plan_detail(db, user, item.plan_id)


def _owned_plan_or_none(db: Session, user: User, plan_id: uuid.UUID) -> LearningPlan | None:
    plan = db.get(LearningPlan, plan_id)
    return plan if plan and plan.user_id == user.id else None


def delete_plan(db: Session, user: User, plan_id: uuid.UUID) -> None:
    db.delete(_owned_plan(db, user, plan_id))
    db.commit()


# ------------------------------------------------------------ opportunities


def opportunity_out(o: SavedOpportunity, today: date | None = None) -> dict[str, Any]:
    today = today or date.today()
    data = {c.key: getattr(o, c.key) for c in o.__mapper__.column_attrs if c.key != "user_id"}
    data["is_expired"] = o.deadline is not None and o.deadline < today
    data["days_to_deadline"] = (o.deadline - today).days if o.deadline else None
    return data


def list_opportunities(db: Session, user: User) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(SavedOpportunity)
        .where(SavedOpportunity.user_id == user.id)
        .order_by(SavedOpportunity.deadline.asc().nulls_last(), SavedOpportunity.created_at.desc())
    )
    return [opportunity_out(o) for o in rows]


def _owned_opportunity(db: Session, user: User, opp_id: uuid.UUID) -> SavedOpportunity:
    opp = db.get(SavedOpportunity, opp_id)
    if opp is None or opp.user_id != user.id:
        raise NotFound("Opportunity not found.", code="opportunity_not_found")
    return opp


def create_opportunity(db: Session, user: User, values: dict[str, Any]) -> dict[str, Any]:
    opp = SavedOpportunity(user_id=user.id, **values)
    db.add(opp)
    db.commit()
    return opportunity_out(opp)


def update_opportunity(db: Session, user: User, opp_id: uuid.UUID, values: dict[str, Any]) -> dict[str, Any]:
    opp = _owned_opportunity(db, user, opp_id)
    for field, value in values.items():
        setattr(opp, field, value)
    db.commit()
    db.refresh(opp)
    return opportunity_out(opp)


def delete_opportunity(db: Session, user: User, opp_id: uuid.UUID) -> None:
    db.delete(_owned_opportunity(db, user, opp_id))
    db.commit()


# --------------------------------------------------------------- progress


def progress_summary(db: Session, user: User) -> dict[str, Any]:
    plan = active_plan(db, user)
    upcoming = []
    if plan:
        upcoming = [i for i in plan["items"] if i["status"] != "done"][:3]
    opps = list_opportunities(db, user)
    soon = [
        o
        for o in opps
        if o["days_to_deadline"] is not None and 0 <= o["days_to_deadline"] <= 14 and o["status"] in ("saved", "applied")
    ]
    return {
        "has_profile": db.get(CareerProfile, user.id) is not None,
        "skills_reported": len(get_user_skills(db, user)),
        "plan": None if plan is None else {k: plan[k] for k in ("id", "title", "status", "role", "progress")},
        "next_items": upcoming,
        "opportunities": {
            "total": len(opps),
            "deadlines_within_14_days": soon,
            "expired_still_open": sum(1 for o in opps if o["is_expired"] and o["status"] == "saved"),
        },
    }
