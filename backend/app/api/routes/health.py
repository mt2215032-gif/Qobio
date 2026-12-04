"""Liveness, readiness and basic operational metrics."""

from fastapi import APIRouter, Depends, Header
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import NotFound, ServiceUnavailable, Unauthorized
from app.core.metrics import metrics
from app.core.security import tokens_equal
from app.database import get_db
from app.llm.factory import provider_status

router = APIRouter(tags=["platform"])


@router.get("/health", summary="Liveness check")
def health() -> dict:
    return {"status": "ok"}


@router.get("/ready", summary="Readiness check (database reachable, migrations applied)")
def ready(db: Session = Depends(get_db)) -> dict:
    try:
        version = db.execute(text("SELECT version_num FROM alembic_version")).scalar()
    except Exception as exc:  # noqa: BLE001 - any DB failure means not ready
        raise ServiceUnavailable("Database is not ready.", code="database_unavailable") from exc
    return {"status": "ready", "schema_version": version, "ai": provider_status()}


@router.get(
    "/ops/metrics",
    summary="Operational counters (no user data)",
    description="Requires `Authorization: Bearer <METRICS_TOKEN>`. Disabled in production when METRICS_TOKEN is not set.",
)
def ops_metrics(authorization: str | None = Header(default=None)) -> dict:
    settings = get_settings()
    if settings.metrics_token:
        supplied = (authorization or "").removeprefix("Bearer ").strip()
        if not supplied or not tokens_equal(supplied, settings.metrics_token):
            raise Unauthorized("Metrics token required.")
    elif settings.app_env == "production":
        raise NotFound("Not found.")
    return metrics.snapshot()
