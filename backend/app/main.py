"""Qubico API application."""

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes import assistant, auth, business, career, health, users
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging, log_event, request_id_var
from app.core.metrics import metrics
from app.core.security import tokens_equal

logger = logging.getLogger("qubico.api")

API_PREFIX = "/api/v1"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id_var.get(),
                "details": details or {},
            }
        },
    )


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="Qubico API",
        version="0.1.0",
        description=(
            "API for the Qubico platform (Career and Business modules).\n\n"
            "**Authentication:** session cookie `qubico_session` set by `/auth/login` or `/auth/register`.\n\n"
            "**CSRF:** every POST/PUT/PATCH/DELETE must send header `X-CSRF-Token` equal to the "
            "`qubico_csrf` cookie (obtain it from `GET /auth/csrf`).\n\n"
            '**Errors:** `{"error": {"code", "message", "request_id", "details"}}`.'
        ),
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if 8 <= len(incoming) <= 64 and incoming.replace("-", "").isalnum() else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        try:
            # CSRF: double-submit cookie for every state-changing API request.
            if request.method in UNSAFE_METHODS and request.url.path.startswith(API_PREFIX):
                cookie = request.cookies.get(settings.csrf_cookie_name, "")
                header = request.headers.get("x-csrf-token", "")
                if not cookie or not header or not tokens_equal(cookie, header):
                    response = _error(403, "csrf_failed", "Missing or invalid CSRF token. Reload the page and try again.")
                    return response
            response = await call_next(request)
        except Exception:  # noqa: BLE001 - last-resort handler, logged below
            logger.exception("unhandled error", extra={"fields": {"path": request.url.path}})
            response = _error(500, "internal_error", "Something went wrong on our side. Please try again.")
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            request_id_var.reset(token)
        route = request.scope.get("route")
        route_name = f"{request.method} {getattr(route, 'path', 'unmatched')}"
        metrics.observe_request(route_name, response.status_code, duration_ms)
        log_event(
            logger,
            "request",
            route=route_name,
            status=response.status_code,
            duration_ms=round(duration_ms, 1),
            request_id=request_id,
        )
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = response.headers.get("Cache-Control", "no-store")
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        return _error(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError):
        fields = [
            {"loc": [str(p) for p in err.get("loc", [])[1:]], "type": err.get("type"), "msg": err.get("msg")}
            for err in exc.errors()
        ]
        return _error(422, "validation_error", "Some fields are invalid.", {"fields": fields})

    for module in (health, auth, users, career, business, assistant):
        app.include_router(module.router, prefix=API_PREFIX)
    return app


app = create_app()
