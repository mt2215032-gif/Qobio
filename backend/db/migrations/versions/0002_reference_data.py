"""Curated career reference data (db/sql/002_reference_data.sql).

Revision ID: 0002
Revises: 0001
"""

from alembic import op

from db.migrations.sql_loader import run_sql_file

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file("002_reference_data.sql")


def downgrade() -> None:
    op.execute("DELETE FROM learning_resources")
    op.execute("DELETE FROM role_skill_requirements")
    op.execute("DELETE FROM career_roles")
    op.execute("DELETE FROM skills")
