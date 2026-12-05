# Qubico

Arabic-first (Egyptian Arabic, with English) assistant for two groups:

- **Career** — students and job seekers: target role, self-rated skills, a weighted skills-gap,
  a staged learning plan with curated resources, and a tracker for opportunities the user adds.
- **Business** — small shops: upload a CSV/XLSX sales file, check data quality, confirm column
  mapping, then get sales/profit/inventory analysis, a backtested revenue forecast, what-if
  scenarios, customer segments with an evaluated "overdue customer" rule, products bought
  together (checked on later orders), a budget-constrained reorder plan solved as an integer
  program, and recommendations the owner can accept, reject or annotate.

Every number is computed by deterministic Python (pandas; SciPy's HiGHS solver for the reorder plan). The language model, when configured,
only writes explanations, and those are checked against the computed figures before they are shown.
With no model configured the product still works fully, using templates.

> Status: MVP. Read [`docs/verification-report.md`](docs/verification-report.md) for exactly what
> is tested, what is not, what needs credentials and what is not built yet.

## Quick start (Docker)

```bash
docker compose up --build
```

Open http://localhost:3000. The browser talks only to the web app; `/api/*` is proxied to the API.
Two synthetic demo files (generated, not real data) are in `backend/demo/`:
`demo_sales_synthetic.csv` (one line per invoice, Arabic headers) for sales, profit, inventory and
forecasts, and `demo_orders_synthetic.csv` (multi-line orders with customer IDs and stock) for the
Customers, Bought together and Reorder plan tabs.

The audit against the full product brief and the order of upcoming work are in
[`docs/audit-and-plan.md`](docs/audit-and-plan.md).

## Local development

Requirements: Python 3.13, Node 22, PostgreSQL 16.

```bash
cd backend
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env            # adjust DATABASE_URL if needed
.venv/bin/alembic upgrade head  # applies db/sql/*.sql
.venv/bin/uvicorn app.main:app --reload --reload-dir app
```

```bash
cd frontend
npm ci
npm run dev                     # http://localhost:3000, proxies /api to 127.0.0.1:8000
```

API reference (OpenAPI): http://127.0.0.1:8000/api/v1/docs

## Tests

| Layer | Command | Notes |
|---|---|---|
| Backend unit + integration | `cd backend && .venv/bin/pytest` | needs PostgreSQL database `qubico_test` |
| AI evals (offline) | `cd backend && .venv/bin/python -m evals.run_evals` | `--live` needs an LLM provider |
| Frontend unit | `cd frontend && npm test` | vitest + Testing Library |
| End-to-end | `cd frontend && npm run e2e` | needs the stack running; see [docs/testing.md](docs/testing.md) |

## Documentation

- [Architecture and agent design](docs/architecture.md) (including the LangGraph decision)
- [Database](docs/database.md) — the schema is hand-written SQL
- [API](docs/api.md)
- [Security](docs/security.md)
- [Design system](docs/design-system.md)
- [Testing](docs/testing.md)
- [Deployment](docs/deployment.md)
- [Verification report](docs/verification-report.md)

## Repository layout

```
backend/   FastAPI app, SQL schema (db/sql), Alembic runner, analysis engine, agents, tests, evals
frontend/  Next.js app (App Router, TypeScript, Tailwind), unit tests, Playwright e2e
docs/      Documentation
```
