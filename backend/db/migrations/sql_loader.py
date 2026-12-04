"""Executes a SQL file from db/sql inside the current Alembic transaction."""

from pathlib import Path

from alembic import op

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def run_sql_file(name: str) -> None:
    sql = (SQL_DIR / name).read_text(encoding="utf-8")
    # The raw DB-API cursor, called without parameters, sends the script
    # unchanged (so '%' in LIKE patterns and $$-quoted bodies work as in psql).
    # It shares the connection, and therefore the transaction, with Alembic.
    dbapi_connection = op.get_bind().connection.dbapi_connection
    with dbapi_connection.cursor() as cursor:
        cursor.execute(sql)
