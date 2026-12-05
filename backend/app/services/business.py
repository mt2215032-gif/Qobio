"""Business workspace service: uploads, mapping, analyses, recommendations.

Every function that takes an id re-checks that the current user is a member
of the owning workspace (via app.api.deps.require_workspace).
"""

import hashlib
import threading
import time
import uuid
from collections import OrderedDict
from datetime import UTC, datetime
from typing import Any

import pandas as pd
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.api.deps import require_workspace
from app.core.config import get_settings
from app.core.errors import AppError, NotFound
from app.models import (
    AnalysisRun,
    BusinessMembership,
    BusinessWorkspace,
    DatasetColumn,
    Recommendation,
    UploadedDataset,
    User,
)
from app.services import audit
from app.services.storage import get_storage
from app.tools.data_analysis import (
    associations,
    customers,
    forecasting,
    ingest,
    mapping,
    metrics,
    profiling,
    recommendations,
    reorder,
    scenario,
)

# --------------------------------------------------------------------------
# Workspaces
# --------------------------------------------------------------------------


def create_workspace(db: Session, user: User, name: str, industry: str, currency: str) -> BusinessWorkspace:
    workspace = BusinessWorkspace(name=name.strip(), industry=industry, currency=currency, created_by=user.id)
    db.add(workspace)
    db.flush()
    db.add(BusinessMembership(workspace_id=workspace.id, user_id=user.id, role="owner"))
    audit.record(db, "workspace.created", user_id=user.id, resource_type="workspace", resource_id=workspace.id)
    db.commit()
    return workspace


def list_workspaces(db: Session, user: User) -> list[tuple[BusinessWorkspace, str, int]]:
    counts = select(UploadedDataset.workspace_id, func.count().label("n")).group_by(UploadedDataset.workspace_id).subquery()
    rows = db.execute(
        select(BusinessWorkspace, BusinessMembership.role, func.coalesce(counts.c.n, 0))
        .join(BusinessMembership, BusinessMembership.workspace_id == BusinessWorkspace.id)
        .outerjoin(counts, counts.c.workspace_id == BusinessWorkspace.id)
        .where(BusinessMembership.user_id == user.id)
        .order_by(BusinessWorkspace.created_at)
    ).all()
    return [(w, role, n) for w, role, n in rows]


def membership_role(db: Session, user: User, workspace_id: uuid.UUID) -> str:
    return db.scalar(
        select(BusinessMembership.role).where(
            BusinessMembership.workspace_id == workspace_id, BusinessMembership.user_id == user.id
        )
    )


def delete_workspace(db: Session, user: User, workspace_id: uuid.UUID) -> None:
    workspace = require_workspace(db, user, workspace_id, "owner")
    keys = list(db.scalars(select(UploadedDataset.storage_key).where(UploadedDataset.workspace_id == workspace.id)))
    db.delete(workspace)
    audit.record(db, "workspace.deleted", user_id=user.id, resource_type="workspace", resource_id=workspace_id)
    db.commit()
    storage = get_storage()
    for key in keys:
        storage.delete(key)


# --------------------------------------------------------------------------
# Datasets
# --------------------------------------------------------------------------


class _FrameCache:
    """Small LRU cache of parsed files, keyed by content hash."""

    def __init__(self, size: int = 8) -> None:
        self._data: OrderedDict[str, pd.DataFrame] = OrderedDict()
        self._lock = threading.Lock()
        self._size = size

    def get(self, key: str) -> pd.DataFrame | None:
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
                return self._data[key]
        return None

    def put(self, key: str, frame: pd.DataFrame) -> None:
        with self._lock:
            self._data[key] = frame
            self._data.move_to_end(key)
            while len(self._data) > self._size:
                self._data.popitem(last=False)


_frames = _FrameCache()


def upload_dataset(db: Session, user: User, workspace_id: uuid.UUID, filename: str, data: bytes) -> UploadedDataset:
    settings = get_settings()
    workspace = require_workspace(db, user, workspace_id, "editor")
    if len(data) > settings.max_upload_bytes:
        raise ingest.UploadRejected(
            f"The file is larger than {settings.max_upload_bytes // (1024 * 1024)} MB.",
            code="file_too_large",
            details={"limit_bytes": settings.max_upload_bytes},
        )
    parsed = ingest.parse_upload(filename, data, max_rows=settings.max_dataset_rows, max_columns=settings.max_dataset_columns)
    report, profiles = profiling.quality_report(parsed.frame, parsed.notes)
    suggestion = mapping.suggest_mapping(report["columns"])
    report["mapping_suggestion"] = suggestion

    sha = hashlib.sha256(data).hexdigest()
    storage = get_storage()
    key = storage.new_key(workspace.id, parsed.file_format)
    storage.save(key, data)
    safe_name = ingest.clean_header(filename.replace("/", "_").replace("\\", "_"), 0)[:255]
    dataset = UploadedDataset(
        workspace_id=workspace.id,
        uploaded_by=user.id,
        original_filename=safe_name,
        storage_key=key,
        file_format=parsed.file_format,
        size_bytes=len(data),
        sha256=sha,
        row_count=report["row_count"],
        column_count=report["column_count"],
        status="ready" if suggestion["confident"] else "needs_mapping",
        quality_report=report,
        column_mapping=suggestion["mapping"],
        mapping_confirmed_at=None,
    )
    db.add(dataset)
    try:
        db.flush()
        for p in profiles:
            db.add(
                DatasetColumn(
                    dataset_id=dataset.id,
                    position=p.position,
                    name=p.name[:255],
                    inferred_type=p.inferred_type,
                    null_count=p.null_count,
                    distinct_count=p.distinct_count,
                    sample_values=p.sample_values,
                )
            )
        audit.record(
            db,
            "dataset.uploaded",
            user_id=user.id,
            resource_type="dataset",
            resource_id=dataset.id,
            size_bytes=len(data),
            rows=report["row_count"],
        )
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(key)
        raise
    _frames.put(sha, parsed.frame)
    return dataset


def get_dataset(db: Session, user: User, dataset_id: uuid.UUID, min_role: str = "viewer") -> UploadedDataset:
    dataset = db.get(UploadedDataset, dataset_id)
    if dataset is None:
        raise NotFound("Dataset not found.", code="dataset_not_found")
    try:
        require_workspace(db, user, dataset.workspace_id, min_role)
    except NotFound:
        raise NotFound("Dataset not found.", code="dataset_not_found") from None
    return dataset


def list_datasets(db: Session, user: User, workspace_id: uuid.UUID) -> list[UploadedDataset]:
    require_workspace(db, user, workspace_id)
    return list(
        db.scalars(
            select(UploadedDataset)
            .where(UploadedDataset.workspace_id == workspace_id)
            .order_by(UploadedDataset.created_at.desc())
        )
    )


def load_frame(dataset: UploadedDataset) -> pd.DataFrame:
    cached = _frames.get(dataset.sha256)
    if cached is not None:
        return cached
    settings = get_settings()
    data = get_storage().read(dataset.storage_key)
    parsed = ingest.parse_upload(
        f"file.{dataset.file_format}", data, max_rows=settings.max_dataset_rows, max_columns=settings.max_dataset_columns
    )
    _frames.put(dataset.sha256, parsed.frame)
    return parsed.frame


def preview(dataset: UploadedDataset, limit: int) -> dict[str, Any]:
    frame = load_frame(dataset)
    head = frame.head(limit)
    rows = [[None if pd.isna(v) else str(v)[:200] for v in row] for row in head.itertuples(index=False)]
    return {"columns": [str(c) for c in frame.columns], "rows": rows, "total_rows": int(len(frame))}


def set_mapping(db: Session, user: User, dataset_id: uuid.UUID, new_mapping: dict[str, str]) -> UploadedDataset:
    dataset = get_dataset(db, user, dataset_id, "editor")
    problems = mapping.validate_mapping(new_mapping, dataset.quality_report["columns"])
    if problems:
        raise AppError(
            "The column mapping is not valid.", code="mapping_invalid", status_code=422, details={"problems": problems}
        )
    dataset.column_mapping = new_mapping
    dataset.status = "ready"
    dataset.mapping_confirmed_at = datetime.now(UTC)
    db.commit()
    return dataset


def delete_dataset(db: Session, user: User, dataset_id: uuid.UUID) -> None:
    dataset = get_dataset(db, user, dataset_id, "editor")
    key = dataset.storage_key
    db.delete(dataset)
    audit.record(db, "dataset.deleted", user_id=user.id, resource_type="dataset", resource_id=dataset_id)
    db.commit()
    get_storage().delete(key)


# --------------------------------------------------------------------------
# Analyses
# --------------------------------------------------------------------------


def _prepare(dataset: UploadedDataset) -> metrics.Prepared:
    if dataset.status != "ready":
        raise AppError(
            "Confirm the column mapping before running an analysis.",
            code="mapping_required",
            status_code=409,
            details={"dataset_id": str(dataset.id)},
        )
    date_col = dataset.column_mapping["date"]
    date_format = next((c.get("date_format") for c in dataset.quality_report["columns"] if c["name"] == date_col), None)
    return metrics.prepare(load_frame(dataset), dataset.column_mapping, date_format)


def _record_run(
    db: Session, user: User, dataset: UploadedDataset, kind: str, params: dict[str, Any], result: dict[str, Any], started: float
) -> AnalysisRun:
    status = "completed" if result.get("status") == "ok" else "rejected"
    run = AnalysisRun(
        workspace_id=dataset.workspace_id,
        dataset_id=dataset.id,
        kind=kind,
        status=status,
        parameters=params,
        result=result,
        created_by=user.id,
        error_code=None if status == "completed" else result.get("reason") or result.get("status"),
        duration_ms=int((time.perf_counter() - started) * 1000),
    )
    db.add(run)
    db.flush()
    return run


def run_overview(db: Session, user: User, dataset_id: uuid.UUID) -> tuple[AnalysisRun, list[Recommendation]]:
    dataset = get_dataset(db, user, dataset_id)
    workspace = db.get(BusinessWorkspace, dataset.workspace_id)
    started = time.perf_counter()
    prep = _prepare(dataset)
    result = metrics.compute_overview(prep)
    result["currency"] = workspace.currency
    result["dataset"] = {"id": str(dataset.id), "filename": dataset.original_filename}
    run = _record_run(db, user, dataset, "overview", {}, result, started)
    recs = []
    for rec in recommendations.build_recommendations(result, workspace.currency):
        row = Recommendation(workspace_id=dataset.workspace_id, analysis_run_id=run.id, **rec)
        db.add(row)
        recs.append(row)
    db.commit()
    return run, recs


def run_forecast(db: Session, user: User, dataset_id: uuid.UUID) -> AnalysisRun:
    dataset = get_dataset(db, user, dataset_id)
    started = time.perf_counter()
    result = forecasting.forecast_revenue(_prepare(dataset))
    result["currency"] = db.get(BusinessWorkspace, dataset.workspace_id).currency
    run = _record_run(db, user, dataset, "forecast", {}, result, started)
    db.commit()
    return run


def run_scenario(db: Session, user: User, dataset_id: uuid.UUID, params: scenario.ScenarioInput) -> AnalysisRun:
    dataset = get_dataset(db, user, dataset_id)
    started = time.perf_counter()
    result = scenario.run_scenario(_prepare(dataset), params)
    result["currency"] = db.get(BusinessWorkspace, dataset.workspace_id).currency
    run = _record_run(db, user, dataset, "scenario", params.model_dump(), result, started)
    db.commit()
    return run


def _run_with_recommendations(
    db: Session, user: User, dataset_id: uuid.UUID, kind: str, compute, build_recs
) -> tuple[AnalysisRun, list[Recommendation]]:
    dataset = get_dataset(db, user, dataset_id)
    workspace = db.get(BusinessWorkspace, dataset.workspace_id)
    started = time.perf_counter()
    result = compute(_prepare(dataset))
    result["currency"] = workspace.currency
    run = _record_run(db, user, dataset, kind, {}, result, started)
    recs = []
    for rec in build_recs(result, workspace.currency):
        row = Recommendation(workspace_id=dataset.workspace_id, analysis_run_id=run.id, **rec)
        db.add(row)
        recs.append(row)
    db.commit()
    return run, recs


def run_customers(db: Session, user: User, dataset_id: uuid.UUID) -> tuple[AnalysisRun, list[Recommendation]]:
    """RFM segments and the lapsing baseline (app/tools/data_analysis/customers.py)."""
    return _run_with_recommendations(
        db, user, dataset_id, "customers", customers.compute_customers, recommendations.build_customer_recommendations
    )


def run_associations(db: Session, user: User, dataset_id: uuid.UUID) -> tuple[AnalysisRun, list[Recommendation]]:
    """Products bought together (app/tools/data_analysis/associations.py)."""
    return _run_with_recommendations(
        db,
        user,
        dataset_id,
        "associations",
        associations.compute_associations,
        recommendations.build_association_recommendations,
    )


def run_reorder(db: Session, user: User, dataset_id: uuid.UUID, params: reorder.ReorderInput) -> AnalysisRun:
    """Budget-constrained reorder plan. Produces a plan to review; it never places an order."""
    dataset = get_dataset(db, user, dataset_id)
    started = time.perf_counter()
    result = reorder.optimise_reorder(_prepare(dataset), params)
    result["currency"] = db.get(BusinessWorkspace, dataset.workspace_id).currency
    run = _record_run(db, user, dataset, "reorder", params.model_dump(), result, started)
    db.commit()
    return run


def get_run(db: Session, user: User, run_id: uuid.UUID) -> AnalysisRun:
    run = db.get(AnalysisRun, run_id)
    if run is None:
        raise NotFound("Analysis not found.", code="analysis_not_found")
    try:
        require_workspace(db, user, run.workspace_id)
    except NotFound:
        raise NotFound("Analysis not found.", code="analysis_not_found") from None
    return run


def list_runs(
    db: Session, user: User, workspace_id: uuid.UUID, limit: int, offset: int, kind: str | None = None
) -> tuple[list[AnalysisRun], int]:
    require_workspace(db, user, workspace_id)
    stmt = select(AnalysisRun).where(AnalysisRun.workspace_id == workspace_id)
    if kind:
        stmt = stmt.where(AnalysisRun.kind == kind)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = list(db.scalars(stmt.order_by(AnalysisRun.created_at.desc()).limit(limit).offset(offset)))
    return rows, total


def latest_ready_dataset(db: Session, user: User, workspace_id: uuid.UUID) -> UploadedDataset | None:
    require_workspace(db, user, workspace_id)
    return db.scalar(
        select(UploadedDataset)
        .where(UploadedDataset.workspace_id == workspace_id)
        .order_by(UploadedDataset.created_at.desc())
        .limit(1)
    )


# --------------------------------------------------------------------------
# Recommendations
# --------------------------------------------------------------------------


def list_recommendations(db: Session, user: User, workspace_id: uuid.UUID, status: str | None) -> list[Recommendation]:
    require_workspace(db, user, workspace_id)
    stmt = select(Recommendation).where(Recommendation.workspace_id == workspace_id)
    if status:
        stmt = stmt.where(Recommendation.status == status)
    return list(db.scalars(stmt.order_by(Recommendation.created_at.desc()).limit(200)))


def decide_recommendation(db: Session, user: User, rec_id: uuid.UUID, status: str, note: str | None) -> Recommendation:
    rec = db.get(Recommendation, rec_id)
    if rec is None:
        raise NotFound("Recommendation not found.", code="recommendation_not_found")
    try:
        require_workspace(db, user, rec.workspace_id, "editor")
    except NotFound:
        raise NotFound("Recommendation not found.", code="recommendation_not_found") from None
    rec.status = status
    rec.owner_note = note
    if status == "proposed":
        rec.decided_at, rec.decided_by = None, None
    else:
        rec.decided_at, rec.decided_by = datetime.now(UTC), user.id
    db.commit()
    return rec


def delete_analysis_history(db: Session, user: User, workspace_id: uuid.UUID) -> int:
    require_workspace(db, user, workspace_id, "owner")
    deleted = db.execute(delete(AnalysisRun).where(AnalysisRun.workspace_id == workspace_id)).rowcount
    audit.record(db, "workspace.history_deleted", user_id=user.id, resource_type="workspace", resource_id=workspace_id)
    db.commit()
    return deleted
