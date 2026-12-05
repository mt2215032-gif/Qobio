# Database

PostgreSQL 16. **The schema is hand-written SQL** and is the source of truth:

| File | Content |
|---|---|
| `backend/db/sql/001_schema.sql` | 24 tables, constraints (CHECK, UNIQUE, foreign keys with explicit `ON DELETE`), indexes |
| `backend/db/sql/001_schema_down.sql` | Reverses 001 |
| `backend/db/sql/002_reference_data.sql` | Career reference data: 5 roles, 26 skills, 40 role requirements, 25 learning resources |
| `backend/db/sql/003_more_analysis_kinds.sql` (+ `_down`) | Widens `analysis_runs.kind` to `customers`, `associations`, `reorder` (revision 0003) |

Alembic is only the runner. Each revision in `backend/db/migrations/versions/` calls
`run_sql_file(...)` on one of these files, so `alembic upgrade head` / `downgrade` keep the
version history while the SQL stays readable and reviewable on its own.

The SQLAlchemy models in `backend/app/models/` mirror the SQL. They are not used to create
tables. `tests/test_schema_matches_models.py` fails if any table or column in the models
differs from the database that the SQL created (drift test).

## Tables

| Area | Tables |
|---|---|
| Identity | `users`, `user_sessions` (hashed session tokens), `password_reset_tokens` (hashed, single use), `audit_events` |
| Assistant | `conversations`, `messages`, `agent_workflows`, `workflow_events` (step name/status/duration only), `llm_usage` (daily quota) |
| Career reference | `career_roles`, `skills`, `role_skill_requirements`, `learning_resources` |
| Career user data | `career_profiles`, `user_skills`, `learning_plans`, `learning_plan_items`, `saved_opportunities` |
| Business | `business_workspaces`, `business_memberships` (owner/editor/viewer), `uploaded_datasets`, `dataset_columns`, `analysis_runs`, `recommendations` |

Notes:

- User-owned rows cascade on account deletion. Workspaces are reached only through
  `business_memberships`, which is how isolation between users is enforced in queries.
- At most one active learning plan per user (partial unique index).
- Analysis results are stored as JSONB with the parameters used, so any past result can be
  shown again exactly as it was computed.
- Learning resource URLs are curated and stored with a `reviewed_on` date. They have **not** been
  re-checked from this environment; see the verification report.

## Changing the schema

1. Add `backend/db/sql/00N_<name>.sql` (and a down file if the change is reversible).
2. Add an Alembic revision that calls `run_sql_file` for it.
3. Update the models in `app/models/` to match. The drift test will tell you if you missed something.
