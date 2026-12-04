"""The SQL files are the source of truth; the ORM must mirror them exactly."""

from sqlalchemy import inspect

from app.database import get_engine
from app.models import Base


def test_every_table_and_column_matches_the_sql_schema():
    inspector = inspect(get_engine())
    db_tables = set(inspector.get_table_names()) - {"alembic_version"}
    orm_tables = set(Base.metadata.tables)
    assert db_tables == orm_tables

    for name, table in Base.metadata.tables.items():
        db_columns = {c["name"]: c for c in inspector.get_columns(name)}
        orm_columns = {c.name: c for c in table.columns}
        assert set(db_columns) == set(orm_columns), name
        for col_name, orm_col in orm_columns.items():
            assert db_columns[col_name]["nullable"] == orm_col.nullable, f"{name}.{col_name} nullability"
        db_pk = set(inspector.get_pk_constraint(name)["constrained_columns"])
        assert db_pk == {c.name for c in table.primary_key.columns}, f"{name} primary key"
        db_fks = {(tuple(fk["constrained_columns"]), fk["referred_table"]) for fk in inspector.get_foreign_keys(name)}
        orm_fks = {((fk.parent.name,), fk.column.table.name) for fk in table.foreign_keys}
        assert db_fks == orm_fks, f"{name} foreign keys"


def test_reference_data_is_seeded(db):
    from sqlalchemy import func, select

    from app.models import CareerRole, LearningResource, RoleSkillRequirement, Skill

    assert db.scalar(select(func.count()).select_from(Skill)) == 26
    assert db.scalar(select(func.count()).select_from(CareerRole)) == 5
    assert db.scalar(select(func.count()).select_from(RoleSkillRequirement)) == 40
    urls = db.scalars(select(LearningResource.url)).all()
    assert urls and all(u.startswith("https://") for u in urls)
