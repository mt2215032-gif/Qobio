"""Application settings, read from environment variables (and .env)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://qubico:qubico_dev@localhost:5432/qubico"

    # Sessions & cookies
    session_ttl_hours: int = Field(default=24 * 7, ge=1, le=24 * 90)
    cookie_secure: bool = False
    session_cookie_name: str = "qubico_session"
    csrf_cookie_name: str = "qubico_csrf"

    # Password reset: links point at the frontend
    frontend_base_url: str = "http://localhost:3000"
    password_reset_ttl_minutes: int = 30
    # "console" writes reset links to the server log (development only);
    # "disabled" turns password reset off. Real email delivery needs an
    # email provider integration that is not part of this version.
    email_backend: Literal["console", "disabled"] = "console"

    # File uploads
    storage_dir: Path = BACKEND_DIR / "var" / "uploads"
    max_upload_bytes: int = 10 * 1024 * 1024
    max_dataset_rows: int = 200_000
    max_dataset_columns: int = 100

    # AI provider
    llm_provider: Literal["none", "anthropic", "mock"] = "none"
    anthropic_model: str = "claude-opus-5-5"
    llm_timeout_seconds: float = Field(default=60.0, gt=0, le=300)
    llm_max_retries: int = Field(default=2, ge=0, le=5)
    llm_daily_calls_per_user: int = Field(default=200, ge=0)
    llm_refusal_fallback: bool = True

    # Orchestrator limits
    workflow_step_timeout_seconds: float = 30.0
    workflow_total_timeout_seconds: float = 90.0
    workflow_max_steps: int = 12

    # Rate limits (requests per minute)
    rate_limit_auth_per_minute: int = 10
    rate_limit_assistant_per_minute: int = 20
    rate_limit_upload_per_minute: int = 10

    # Operational metrics endpoint: requires this bearer token when set.
    metrics_token: str | None = None

    log_level: str = "INFO"

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.app_env == "production":
            if self.llm_provider == "mock":
                raise ValueError("LLM_PROVIDER=mock is not allowed in production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production.")
            if self.email_backend == "console":
                raise ValueError(
                    "EMAIL_BACKEND=console writes reset links to logs; use 'disabled' in production "
                    "until an email provider is integrated."
                )
        return self

    @property
    def password_reset_enabled(self) -> bool:
        return self.email_backend != "disabled"


@lru_cache
def get_settings() -> Settings:
    return Settings()
