"""Test fixtures. Tests run against a real PostgreSQL database built by the
same Alembic migrations (i.e. the SQL files) used in production.

Set TEST_DATABASE_URL to override the default local test database.
"""

import io
import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://qubico:qubico_dev@localhost:5432/qubico_test"
)
os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="qubico-test-uploads-")
os.environ["LLM_PROVIDER"] = "none"
os.environ["EMAIL_BACKEND"] = "console"
os.environ["COOKIE_SECURE"] = "false"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.ratelimit import rate_limiter  # noqa: E402
from app.database import get_engine, get_sessionmaker  # noqa: E402
from app.main import create_app  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]
DEMO_CSV = BACKEND / "demo" / "demo_sales_synthetic.csv"
DEMO_ORDERS_CSV = BACKEND / "demo" / "demo_orders_synthetic.csv"

USER_TABLES = "users, business_workspaces, audit_events, llm_usage"


@pytest.fixture(scope="session", autouse=True)
def database() -> Iterator[None]:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "db" / "migrations"))
    # Exercise the migrations in both directions before using them.
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables() -> Iterator[None]:
    rate_limiter.reset()
    yield
    with get_engine().begin() as conn:
        conn.execute(text(f"TRUNCATE {USER_TABLES} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()


class ApiClient(TestClient):
    """TestClient that performs the CSRF handshake like the frontend does."""

    def __init__(self, app) -> None:
        super().__init__(app)
        token = self.get("/api/v1/auth/csrf").json()["csrf_token"]
        self.headers["X-CSRF-Token"] = token

    def register(
        self, email: str = "user@example.com", password: str = "correct-horse-1", name: str = "Test User", locale: str = "en"
    ) -> dict:
        response = self.post(
            "/api/v1/auth/register", json={"email": email, "password": password, "full_name": name, "preferred_locale": locale}
        )
        assert response.status_code == 201, response.text
        return response.json()


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
def client(app) -> ApiClient:
    return ApiClient(app)


@pytest.fixture
def make_client(app):
    return lambda: ApiClient(app)


@pytest.fixture
def user_client(client) -> ApiClient:
    client.register()
    return client


def csv_bytes(rows: list[list], header: list[str]) -> bytes:
    import csv

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


@pytest.fixture
def workspace(user_client) -> dict:
    response = user_client.post("/api/v1/business/workspaces", json={"name": "Test Shop"})
    assert response.status_code == 201, response.text
    return response.json()


def upload(client: ApiClient, workspace_id: str, filename: str, data: bytes, content_type: str = "text/csv"):
    return client.post(f"/api/v1/business/workspaces/{workspace_id}/datasets", files={"file": (filename, data, content_type)})


@pytest.fixture
def demo_dataset(user_client, workspace) -> dict:
    response = upload(user_client, workspace["id"], "demo.csv", DEMO_CSV.read_bytes())
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def settings():
    return get_settings()
