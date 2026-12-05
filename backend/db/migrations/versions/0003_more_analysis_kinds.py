"""Allow customers, associations and reorder analysis runs (db/sql/003_more_analysis_kinds.sql).

Revision ID: 0003
Revises: 0002
"""

from db.migrations.sql_loader import run_sql_file

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file("003_more_analysis_kinds.sql")


def downgrade() -> None:
    run_sql_file("003_more_analysis_kinds_down.sql")
