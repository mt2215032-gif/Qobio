"""Career module endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database import get_db
from app.models import User
from app.schemas.career import (
    OpportunityIn,
    OpportunityOut,
    OpportunityUpdateIn,
    PlanCreateIn,
    PlanItemUpdateIn,
    PlanStatusIn,
    ProfileIn,
    ProfileOut,
    SkillLevelsIn,
)
from app.services import career as svc

router = APIRouter(prefix="/career", tags=["career"])


@router.get("/roles", summary="Curated career roles")
def roles(db: Session = Depends(get_db), _: User = Depends(current_user)) -> list[dict]:
    return svc.list_roles(db)


@router.get("/roles/{key}", summary="Role requirements with rationale and learning resources")
def role(key: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    return svc.role_detail(db, key)


@router.get("/skills", summary="Skill catalogue")
def skills(db: Session = Depends(get_db), _: User = Depends(current_user)) -> list[dict]:
    return [{"key": s.key, "name_en": s.name_en, "name_ar": s.name_ar, "category": s.category} for s in svc.list_skills(db)]


@router.get("/profile", response_model=ProfileOut | None)
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.get_profile(db, user)


@router.put("/profile", response_model=ProfileOut)
def put_profile(body: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.upsert_profile(db, user, body.model_dump())


@router.get("/my-skills")
def my_skills(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    return svc.get_user_skills(db, user)


@router.put("/my-skills", description="Replaces your self-reported skill levels (0 none … 3 strong).")
def put_my_skills(body: SkillLevelsIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    return svc.set_user_skills(db, user, body.levels)


@router.get("/gap", summary="Skill-gap analysis for a role (defaults to your target role)")
def gap(
    role: str | None = Query(default=None, max_length=60), user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    return svc.skills_gap(db, user, role)


@router.get("/plans")
def plans(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    return svc.list_plans(db, user)


@router.post(
    "/plans",
    status_code=status.HTTP_201_CREATED,
    description="Creates a staged learning plan from the current skill gap. Fails with "
    "`active_plan_exists` unless `replace_active` is true (the old plan is archived).",
)
def create_plan(body: PlanCreateIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    plan = svc.create_plan(db, user, body.role_key, body.replace_active)
    return svc.plan_detail(db, user, plan.id)


@router.get("/plans/active")
def active(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict | None:
    return svc.active_plan(db, user)


@router.get("/plans/{plan_id}")
def plan(plan_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    return svc.plan_detail(db, user, plan_id)


@router.patch("/plans/{plan_id}", description="Pause, resume, complete or archive a plan.")
def plan_status(
    plan_id: uuid.UUID, body: PlanStatusIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    return svc.set_plan_status(db, user, plan_id, body.status)


@router.delete("/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(plan_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    svc.delete_plan(db, user, plan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/plan-items/{item_id}")
def plan_item(
    item_id: uuid.UUID, body: PlanItemUpdateIn, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    return svc.update_item(db, user, item_id, body.status, body.note)


@router.get(
    "/opportunities",
    response_model=list[OpportunityOut],
    description="Opportunities you saved. Qubico does not search for opportunities in this version; "
    "each entry is added by you with its source link.",
)
def opportunities(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.list_opportunities(db, user)


@router.post("/opportunities", response_model=OpportunityOut, status_code=status.HTTP_201_CREATED)
def add_opportunity(body: OpportunityIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.create_opportunity(db, user, body.to_db())


@router.patch("/opportunities/{opp_id}", response_model=OpportunityOut)
def edit_opportunity(
    opp_id: uuid.UUID, body: OpportunityUpdateIn, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    return svc.update_opportunity(db, user, opp_id, body.to_db())


@router.delete("/opportunities/{opp_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_opportunity(opp_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    svc.delete_opportunity(db, user, opp_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/progress", summary="Progress dashboard summary")
def progress(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    return svc.progress_summary(db, user)
