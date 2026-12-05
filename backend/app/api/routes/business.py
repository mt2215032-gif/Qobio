"""Business module endpoints: workspaces, datasets, analyses, recommendations."""

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_workspace
from app.core.config import get_settings
from app.core.ratelimit import rate_limiter
from app.database import get_db
from app.models import User
from app.schemas.business import (
    AnalysisRunOut,
    AnalysisRunSummaryOut,
    DatasetDetailOut,
    DatasetOut,
    MappingIn,
    Page,
    PreviewOut,
    RecommendationDecisionIn,
    RecommendationOut,
    WorkspaceIn,
    WorkspaceOut,
    WorkspaceUpdateIn,
)
from app.services import business as svc
from app.tools.data_analysis.ingest import UploadRejected
from app.tools.data_analysis.mapping import ROLES
from app.tools.data_analysis.reorder import ReorderInput
from app.tools.data_analysis.scenario import ScenarioInput

router = APIRouter(prefix="/business", tags=["business"])


def _ws_out(ws, role: str, count: int = 0) -> WorkspaceOut:
    return WorkspaceOut(
        id=ws.id,
        name=ws.name,
        industry=ws.industry,
        currency=ws.currency,
        role=role,
        created_at=ws.created_at,
        dataset_count=count,
    )


@router.get("/workspaces", response_model=list[WorkspaceOut])
def list_workspaces(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_ws_out(w, role, n) for w, role, n in svc.list_workspaces(db, user)]


@router.post("/workspaces", response_model=WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(body: WorkspaceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ws = svc.create_workspace(db, user, body.name, body.industry, body.currency)
    return _ws_out(ws, "owner")


@router.get("/workspaces/{workspace_id}", response_model=WorkspaceOut)
def get_workspace(workspace_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ws = require_workspace(db, user, workspace_id)
    return _ws_out(ws, svc.membership_role(db, user, workspace_id), len(svc.list_datasets(db, user, workspace_id)))


@router.patch("/workspaces/{workspace_id}", response_model=WorkspaceOut)
def update_workspace(
    workspace_id: uuid.UUID, body: WorkspaceUpdateIn, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    ws = require_workspace(db, user, workspace_id, "owner")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(ws, field, value.strip() if isinstance(value, str) and field == "name" else value)
    db.commit()
    db.refresh(ws)
    return _ws_out(ws, "owner")


@router.delete(
    "/workspaces/{workspace_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Deletes the workspace with all datasets, files, analyses and recommendations. Owner only.",
)
def delete_workspace(workspace_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    svc.delete_workspace(db, user, workspace_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/mapping-roles", summary="Column roles used by column mapping")
def mapping_roles() -> dict:
    return {
        "roles": [{"key": k, "types": sorted(v["types"])} for k, v in ROLES.items()],
        "requirements": ["date", "revenue or (quantity and unit_price)"],
    }


# ---------------------------------------------------------------- datasets


@router.post(
    "/workspaces/{workspace_id}/datasets",
    response_model=DatasetDetailOut,
    status_code=status.HTTP_201_CREATED,
    description="Upload a .csv or .xlsx sales file (max 10 MB by default, first sheet only for Excel). "
    "The file contents are validated, profiled and checked for data-quality issues. "
    "If column roles cannot be identified confidently, `status` is `needs_mapping`.",
    responses={413: {"description": "File too large"}, 422: {"description": "File rejected"}},
)
async def upload_dataset(
    workspace_id: uuid.UUID,
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(f"upload:{user.id}", settings.rate_limit_upload_per_minute)
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise UploadRejected(
            f"The file is larger than {settings.max_upload_bytes // (1024 * 1024)} MB.",
            code="file_too_large",
            status_code=413,
            details={"limit_bytes": settings.max_upload_bytes},
        )
    return svc.upload_dataset(db, user, workspace_id, file.filename or "upload", data)


@router.get("/workspaces/{workspace_id}/datasets", response_model=list[DatasetOut])
def list_datasets(workspace_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.list_datasets(db, user, workspace_id)


@router.get("/datasets/{dataset_id}", response_model=DatasetDetailOut)
def get_dataset(dataset_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.get_dataset(db, user, dataset_id)


@router.get("/datasets/{dataset_id}/preview", response_model=PreviewOut)
def preview_dataset(
    dataset_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return svc.preview(svc.get_dataset(db, user, dataset_id), limit)


@router.put(
    "/datasets/{dataset_id}/mapping",
    response_model=DatasetDetailOut,
    description="Confirm which column plays each role. Required roles: date, and revenue or quantity + unit_price.",
)
def set_mapping(dataset_id: uuid.UUID, body: MappingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.set_mapping(db, user, dataset_id, body.mapping)


@router.delete("/datasets/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    svc.delete_dataset(db, user, dataset_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- analyses


@router.post(
    "/datasets/{dataset_id}/analyses/overview",
    response_model=AnalysisRunOut,
    status_code=status.HTTP_201_CREATED,
    description="Sales, profitability (when cost data exists), inventory movement and recommendations. "
    "All figures are computed deterministically from the dataset.",
)
def analyse_overview(dataset_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    run, _ = svc.run_overview(db, user, dataset_id)
    return run


@router.post(
    "/datasets/{dataset_id}/analyses/forecast",
    response_model=AnalysisRunOut,
    status_code=status.HTTP_201_CREATED,
    description="Revenue forecast with a naive baseline and time-ordered backtest. Returns "
    "`status: rejected` in the result when history is insufficient.",
)
def analyse_forecast(dataset_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.run_forecast(db, user, dataset_id)


@router.post(
    "/datasets/{dataset_id}/scenarios",
    response_model=AnalysisRunOut,
    status_code=status.HTTP_201_CREATED,
    description="What-if arithmetic on observed sales using your assumptions (not a prediction).",
)
def analyse_scenario(
    dataset_id: uuid.UUID, body: ScenarioInput, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    return svc.run_scenario(db, user, dataset_id, body)


@router.post(
    "/datasets/{dataset_id}/analyses/customers",
    response_model=AnalysisRunOut,
    status_code=status.HTTP_201_CREATED,
    description="RFM customer segments and customers overdue against their own purchase rhythm, with a "
    "time-ordered check of that rule. Needs a customer column; `status: rejected` explains what is missing.",
)
def analyse_customers(dataset_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    run, _ = svc.run_customers(db, user, dataset_id)
    return run


@router.post(
    "/datasets/{dataset_id}/analyses/associations",
    response_model=AnalysisRunOut,
    status_code=status.HTTP_201_CREATED,
    description="Products bought in the same order (support, confidence, lift), each checked on later orders. "
    "Needs order id and product columns with multi-product orders.",
)
def analyse_associations(dataset_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    run, _ = svc.run_associations(db, user, dataset_id)
    return run


@router.post(
    "/datasets/{dataset_id}/analyses/reorder",
    response_model=AnalysisRunOut,
    status_code=status.HTTP_201_CREATED,
    description="Integer-programming reorder plan within a budget (HiGHS solver). The solver status is "
    "returned; infeasible requests are reported, not silently relaxed. Nothing is ordered.",
)
def analyse_reorder(dataset_id: uuid.UUID, body: ReorderInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.run_reorder(db, user, dataset_id, body)


@router.get("/workspaces/{workspace_id}/analyses", response_model=Page[AnalysisRunSummaryOut])
def list_analyses(
    workspace_id: uuid.UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    kind: Literal["overview", "forecast", "scenario", "customers", "associations", "reorder"] | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    items, total = svc.list_runs(db, user, workspace_id, limit, offset, kind)
    return Page[AnalysisRunSummaryOut](items=items, total=total, limit=limit, offset=offset)


@router.get("/analyses/{run_id}", response_model=AnalysisRunOut)
def get_analysis(run_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.get_run(db, user, run_id)


@router.delete(
    "/workspaces/{workspace_id}/analyses",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Deletes all analysis history (and its recommendations) for the workspace. Owner only.",
)
def delete_analyses(workspace_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    svc.delete_analysis_history(db, user, workspace_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------- recommendations


@router.get("/workspaces/{workspace_id}/recommendations", response_model=list[RecommendationOut])
def list_recommendations(
    workspace_id: uuid.UUID,
    status_filter: Literal["proposed", "accepted", "rejected", "modified"] | None = Query(default=None, alias="status"),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return svc.list_recommendations(db, user, workspace_id, status_filter)


@router.patch(
    "/recommendations/{rec_id}",
    response_model=RecommendationOut,
    description="Accept, reject or modify (with a note) a recommendation.",
)
def decide(rec_id: uuid.UUID, body: RecommendationDecisionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return svc.decide_recommendation(db, user, rec_id, body.status, body.owner_note)
