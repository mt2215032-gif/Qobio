"""Current-user profile, data export and account deletion."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, client_ip, get_auth
from app.core.errors import AppError
from app.core.security import hash_password, verify_password
from app.database import get_db
from app.models import (
    AnalysisRun,
    BusinessMembership,
    BusinessWorkspace,
    CareerProfile,
    Conversation,
    LearningPlan,
    LearningPlanItem,
    Message,
    Recommendation,
    SavedOpportunity,
    UploadedDataset,
    UserSkill,
)
from app.schemas.auth import AccountDeleteIn, PasswordChangeIn, UserOut, UserUpdateIn
from app.services import audit
from app.services import auth as auth_service
from app.services.storage import get_storage

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def me(auth: AuthContext = Depends(get_auth)) -> UserOut:
    return UserOut.model_validate(auth.user)


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdateIn, auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)) -> UserOut:
    user = auth.user
    if body.full_name is not None:
        user.full_name = " ".join(body.full_name.split())
    if body.preferred_locale is not None:
        user.preferred_locale = body.preferred_locale
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post(
    "/me/password", status_code=status.HTTP_204_NO_CONTENT, description="Changes the password and signs out every other session."
)
def change_password(
    body: PasswordChangeIn, request: Request, auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)
) -> Response:
    if not verify_password(auth.user.password_hash, body.current_password):
        raise AppError("Current password is incorrect.", code="invalid_credentials")
    auth.user.password_hash = hash_password(body.new_password)
    db.add(auth.user)
    auth_service.revoke_all_sessions(db, auth.user.id, except_session=auth.session.id)
    audit.record(db, "user.password_changed", user_id=auth.user.id, ip=client_ip(request))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _rows(db: Session, stmt) -> list[dict]:
    out = []
    for obj in db.scalars(stmt):
        out.append({c.key: getattr(obj, c.key) for c in obj.__mapper__.column_attrs})
    return out


@router.get(
    "/me/export",
    summary="Export all of my data as JSON",
    description="Includes profile, career data, conversations and the business workspaces you own "
    "(metadata, analyses and recommendations; uploaded files are not embedded).",
)
def export_my_data(auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)) -> dict:
    uid = auth.user.id
    owned_ws = select(BusinessMembership.workspace_id).where(
        BusinessMembership.user_id == uid, BusinessMembership.role == "owner"
    )
    conversations = _rows(db, select(Conversation).where(Conversation.user_id == uid))
    conv_ids = [c["id"] for c in conversations]
    plans = _rows(db, select(LearningPlan).where(LearningPlan.user_id == uid))
    audit.record(db, "user.data_exported", user_id=uid)
    db.commit()
    return {
        "user": UserOut.model_validate(auth.user).model_dump(),
        "career_profile": _rows(db, select(CareerProfile).where(CareerProfile.user_id == uid)),
        "skills": _rows(db, select(UserSkill).where(UserSkill.user_id == uid)),
        "learning_plans": plans,
        "learning_plan_items": _rows(db, select(LearningPlanItem).where(LearningPlanItem.plan_id.in_([p["id"] for p in plans]))),
        "saved_opportunities": _rows(db, select(SavedOpportunity).where(SavedOpportunity.user_id == uid)),
        "conversations": conversations,
        "messages": _rows(db, select(Message).where(Message.conversation_id.in_(conv_ids))),
        "workspaces": _rows(db, select(BusinessWorkspace).where(BusinessWorkspace.id.in_(owned_ws))),
        "datasets": _rows(db, select(UploadedDataset).where(UploadedDataset.workspace_id.in_(owned_ws))),
        "analysis_runs": _rows(db, select(AnalysisRun).where(AnalysisRun.workspace_id.in_(owned_ws))),
        "recommendations": _rows(db, select(Recommendation).where(Recommendation.workspace_id.in_(owned_ws))),
    }


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Permanently deletes the account, every workspace where you are the only owner, "
    "their uploaded files, and all personal data. Requires your password.",
)
def delete_me(
    body: AccountDeleteIn,
    request: Request,
    response: Response,
    auth: AuthContext = Depends(get_auth),
    db: Session = Depends(get_db),
) -> Response:
    user = auth.user
    if not verify_password(user.password_hash, body.password):
        raise AppError("Password is incorrect.", code="invalid_credentials")

    # Workspaces where this user is the only owner are deleted with the account.
    owner_counts = (
        select(BusinessMembership.workspace_id, func.count().label("owners"))
        .where(BusinessMembership.role == "owner")
        .group_by(BusinessMembership.workspace_id)
        .subquery()
    )
    sole_owned = list(
        db.scalars(
            select(BusinessMembership.workspace_id)
            .join(owner_counts, owner_counts.c.workspace_id == BusinessMembership.workspace_id)
            .where(BusinessMembership.user_id == user.id, BusinessMembership.role == "owner", owner_counts.c.owners == 1)
        )
    )
    storage_keys = (
        list(db.scalars(select(UploadedDataset.storage_key).where(UploadedDataset.workspace_id.in_(sole_owned))))
        if sole_owned
        else []
    )
    if sole_owned:
        db.execute(delete(BusinessWorkspace).where(BusinessWorkspace.id.in_(sole_owned)))
    audit.record(
        db, "user.deleted", user_id=None, ip=client_ip(request), deleted_user=str(user.id), workspaces_deleted=len(sole_owned)
    )
    db.delete(user)  # cascades to sessions, career data, conversations, memberships
    db.commit()
    storage = get_storage()
    for key in storage_keys:
        storage.delete(key)
    response.status_code = status.HTTP_204_NO_CONTENT
    auth_service.clear_session_cookie(response)
    return response
