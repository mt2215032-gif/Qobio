"""Initial schema (db/sql/001_schema.sql).

Revision ID: 0001
Revises:
"""

from db.migrations.sql_loader import run_sql_file

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file("001_schema.sql")


def downgrade() -> None:
    run_sql_file("001_schema_down.sql")
