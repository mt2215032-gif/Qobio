# Architecture

```
Browser ──► Next.js (frontend, :3000) ──/api/*──► FastAPI (backend, :8000) ──► PostgreSQL
                                                     │
                                                     ├─ analysis engine (pandas, deterministic)
                                                     ├─ career engine (gap formula, plans)
                                                     ├─ orchestrator + agents
                                                     └─ LLM service (optional: anthropic | none | mock)
```

- The browser only talks to the Next.js origin. `/api/*` is rewritten to FastAPI, so session and
  CSRF cookies are first-party and no CORS is needed.
- Locale (`qubico_locale`) and theme (`qubico_theme`) cookies are read on the server and rendered
  into `<html lang dir data-theme>`, so there is no flash of the wrong direction.
- Uploaded files live on disk under `STORAGE_DIR` (a volume in Docker). The database stores
  metadata, the quality report and per-column profiles only.

## Backend modules

| Path | Responsibility |
|---|---|
| `app/api/routes/*` | HTTP layer: validation (Pydantic), auth, rate limits. No business logic. |
| `app/services/*` | Ownership checks and persistence. Every query is scoped to the current user or workspace membership. |
| `app/tools/data_analysis/*` | Ingest (CSV/XLSX, encodings, Arabic digits and dates), profiling and quality issues, column mapping, metrics, forecasting, scenarios, customer segments (`customers.py`), products bought together (`associations.py`), reorder optimisation (`reorder.py`, HiGHS via `scipy.optimize.milp`), recommendations. Pure functions over DataFrames. |
| `app/agents/*` | Intent routing, workflows, orchestrator, verification, message templates (AR/EN). `intelligence_agents.py` holds the customer, bought-together and reorder workflows. |
| `app/llm/*` | Provider-independent interface; Anthropic implementation; mock for tests only. |
| `db/sql/*` | The schema, as SQL. See [database.md](database.md). |

## Assistant: orchestrator and agents

One request runs one **workflow**: a short, fixed list of steps chosen from the intent.

1. **Intent agent** (`intent.py`) — weighted keyword rules in Arabic (including Egyptian forms)
   and English. Only an ambiguous case is sent to the LLM, if one is configured; otherwise the
   user is asked to clarify.
2. **Planning** (`orchestrator.plan`) — picks the workflow for the intent. Steps that need the LLM
   are dropped when no provider is available, so the answer falls back to templates.
3. **Steps** — the domain agents:
   - *Business*: resolve workspace → resolve dataset (newest ready file; says so if a newer one needs mapping)
     → analyse / forecast / simulate → compose sections.
   - *Career*: resolve target role → check self-rated skills → gap → plan.
   - *Research* (`research_opportunities`): **no web search is configured**, so it never invents listings. It
     returns the user's own tracked opportunities and deadlines, and says that search is unavailable.
   - *Memory*: conversations and messages are stored per user. The workflow reads the user's
     profile, skills and workspaces from the database instead of trusting the chat text.
   - *Composer*: builds typed sections (`metrics`, `chart`, `table`, `skills_gap`, `plan`,
     `recommendations`, `options`, `limitations`, `next_steps`) that the frontend renders.
4. **Explain** (optional LLM) — receives only computed facts inside a delimited block, with the
   instruction that this content is data, not instructions.
5. **Verification agent** (`verification.py`) — extracts every number from the narrative and checks
   it against the computed facts, with a tolerance for rounding. Any unsupported number makes the
   whole narrative fall back to the template. The response records `verified`,
   `rejected_fallback` or `deterministic`.

Limits: a maximum step count, a total deadline checked between steps, and a per-step budget.
Each step's name, status and duration are stored in `agent_workflows` and `workflow_events`
(never the message content). An exception or timeout stops the workflow with a clear status.

### Why not LangGraph

LangGraph was evaluated. It suits long-running, branching or cyclic agent graphs with
checkpointing and human-in-the-loop pauses. Qubico's workflows are short, linear and
deterministic-first: four to seven steps, no cycles, and the only "pause" is returning a question
to the user, which ends the request. A plain orchestrator (about 200 lines) gives:

- one dependency fewer, and no framework abstractions between a step and its test;
- explicit limits (steps, deadline, per-step budget) and an audit trail in our own tables;
- trivially testable steps (`tests/test_orchestrator.py` covers timeout, step limit, exceptions,
  injection, fabricated numbers, quota and LLM errors).

Revisit this if workflows need multi-turn branching state, parallel tool calls, or resumable
checkpoints.

## LLM layer

- `LLM_PROVIDER=none` (default): no model calls; template text everywhere.
- `LLM_PROVIDER=anthropic`: uses the official `anthropic` SDK with `ANTHROPIC_MODEL`
  (default `claude-opus-5-5`), a timeout, structured output validated with Pydantic, and a
  per-user daily call quota (`llm_usage` table).
- `LLM_PROVIDER=mock`: deterministic placeholder text for tests. **Refused when `APP_ENV=production`.**

## Frontend

Next.js 16 (App Router) with React 19, TypeScript and Tailwind v4.

- `src/proxy.ts` redirects signed-out users away from app pages. The real access check is the API.
- `src/lib/api.ts` is the only HTTP client. It adds the CSRF header and turns error envelopes into `ApiError`.
- Every message lives in `src/lib/i18n/{en,ar}.ts`. A unit test checks that keys and placeholders
  match, that every key used in the code exists, and that every backend error code has a message.
- Charts are small SVG components (`src/components/charts.tsx`) with keyboard tooltips and a
  table view. See [design-system.md](design-system.md).
