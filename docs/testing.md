# Testing

## Backend — `cd backend`

```bash
.venv/bin/pytest                      # 169 tests; needs PostgreSQL database qubico_test
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/python -m evals.run_evals   # offline AI evals
```

`TEST_DATABASE_URL` defaults to `postgresql+psycopg://qubico:qubico_dev@localhost:5432/qubico_test`.
The schema is created from `db/sql` for each test session.

| File | Covers |
|---|---|
| `test_auth.py` | register/login/logout, CSRF, sessions, password change and reset, rate limits |
| `test_isolation.py` | another user gets 404 on workspaces, datasets, analyses, recommendations, plans, plan items, opportunities and conversations (reads and writes); the assistant refuses another user's workspace or conversation; a viewer cannot modify |
| `test_upload.py` | file type/size/row limits, macro and fake xlsx, cp1256, Arabic digits, mapping flow, deletion |
| `test_analysis.py` | hand-computed totals, profit, comparisons, forecast acceptance/rejection, scenario maths, break-even |
| `test_intelligence.py` | RFM scores and segments, the overdue rule on hand-built customers, its time-ordered evaluation; pair support/confidence/lift against hand calculation, holdout check, out-of-stock marking; reorder plans equal to brute-force optima, infeasible minimum coverage with the budget it needs, input validation; the three endpoints on the orders demo |
| `test_career.py` | gap formula, skill validation, plan lifecycle, opportunities |
| `test_orchestrator.py` | routing to workflows, verification of narrative numbers, injection, invalid LLM output, LLM errors, quota, timeouts, step limit |
| `test_routing.py` | the routing eval cases |
| `test_schema_matches_models.py` | SQL schema ↔ ORM drift; reference data seeded |

### AI evals (`backend/evals`)

The offline evals run in CI without a model: routing accuracy (33 Arabic/English cases),
scenario parameter extraction, verifier accuracy (supported vs. fabricated numbers) and
calculation accuracy on `golden_small.csv` against hand-computed expected values.
`--live` also runs the LLM explanation path and needs `LLM_PROVIDER=anthropic` and credentials.

Caveat: some routing cases were written while tuning the rules, so 1.0 routing accuracy
overstates accuracy on unseen phrasing.

## Frontend — `cd frontend`

```bash
npm run typecheck && npm run lint
npm test          # vitest: 37 tests
npm run build
```

Unit tests check:

- the dictionaries: same keys in both languages, matching placeholders, every key used in code
  exists, and every backend error code has a message;
- number, money, percent and bidi formatting;
- the API client: the CSRF header and the error envelope;
- the open-redirect guard on `?next=`;
- components: confirm button (including its error path), error notice, chart accessibility and table view, meter.

## End-to-end (Playwright) — `cd frontend`

The e2e suite runs against a stack that is already running. It registers about ten accounts in
under a minute, so raise the auth rate limit **for the test backend only**:

```bash
# terminal 1 (backend)
RATE_LIMIT_AUTH_PER_MINUTE=200 .venv/bin/uvicorn app.main:app --port 8000
```

```bash
# terminal 2 (frontend)
npm run build && npm start
```

```bash
# terminal 3
npm run e2e                           # E2E_BASE_URL defaults to http://127.0.0.1:3000
```

Specs: auth round trip, protected-page redirect, Arabic RTL default (desktop and Pixel 7);
upload → analysis → accept recommendation → forecast → what-if on the synthetic demo file;
rejected file type; another user cannot open a workspace; target role → skills → gap → plan
progress; user-added opportunity with its source link; on the orders demo: customer segments with
the overdue rule's check, pairs that held up (planted tea/sugar pair found), an optimal reorder plan
and an infeasible minimum reported as such; honest refusals on the single-line sales demo.

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request:

- **backend**: ruff, migration up/down, pytest, offline evals;
- **frontend**: type check, lint, unit tests, build;
- **e2e**: API and web started fresh, then the Playwright suite.
