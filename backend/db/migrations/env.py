"""Alembic environment.

Migrations in this project are plain SQL files (db/sql/*.sql); each Alembic
revision executes one of them. There is no autogenerate: the SQL is the
source of truth and the ORM models mirror it.
"""

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings


def run_migrations_offline() -> None:
    context.configure(url=get_settings().database_url, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, transaction_per_migration=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
