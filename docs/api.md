# API

Base path `/api/v1`. Full interactive reference (OpenAPI): `/api/v1/docs`.

## Conventions

- **Auth**: an httpOnly session cookie `qubico_session`, set by `POST /auth/register` and `POST /auth/login`.
- **CSRF**: every POST/PUT/PATCH/DELETE must send `X-CSRF-Token` equal to the `qubico_csrf`
  cookie (double-submit). Get the token from `GET /auth/csrf`.
- **Errors**: always `{"error": {"code", "message", "request_id", "details"}}`. Validation errors
  put field problems in `details.fields = [{loc, type, msg}]`. The frontend translates by `code`.
- **Ownership**: IDs in a URL are always checked against the signed-in user's own rows or
  workspace memberships. Someone else's resource returns `404` (not `403`), so its existence is not revealed.
- **Rate limits** (per minute, configurable): auth 10 per IP, uploads 10, assistant 20 per user.

## Endpoint groups

| Group | Main endpoints |
|---|---|
| `/auth` | `csrf`, `register`, `login`, `logout`, `config`, `password-reset/request`, `password-reset/confirm` |
| `/users` | `GET/PATCH /me`, `POST /me/password`, `GET /me/export` (JSON), `DELETE /me` (password required) |
| `/career` | `roles`, `skills`, `profile`, `my-skills` (PUT replaces all), `gap?role=`, `plans` (`replace_active` to replace), `plan-items/{id}`, `opportunities`, `progress` |
| `/business` | `workspaces`, `workspaces/{id}/datasets` (multipart `file`), `datasets/{id}` (+ `/preview`, `/mapping`), `datasets/{id}/analyses/overview`, `/analyses/forecast`, `/analyses/customers`, `/analyses/associations`, `/analyses/reorder` (body: `budget`, `horizon_days`, `objective`, `min_coverage_pct`), `/scenarios`, `workspaces/{id}/analyses`, `analyses/{id}`, `workspaces/{id}/recommendations`, `recommendations/{id}`, `mapping-roles` |
| `/assistant` | `POST /messages`, `conversations` (list, get, delete one or all), `workflows/{id}`, `capabilities` |
| health | `GET /health`, `GET /ready` (checks the database) |

## Analysis results

`POST /business/datasets/{id}/analyses/overview` returns an `analysis_run`. Its `result` holds:

- `totals`, `by_period` (complete/incomplete flag), `comparison`, `by_weekday`;
- `products`, `categories`, `customers`, when those columns are mapped;
- `profitability`: gross profit only, and only when cost data exists. Net profit is always
  `not_computable`, because operating expenses are not in a sales file;
- `inventory`: fast and slow movers, plus stock-out risk when a stock column exists;
- `data_notes`: excluded rows by reason and warnings;
- `lineage`: which column fed which role, and the revenue and cost formulas.

A forecast either returns `status: "ok"` with the chosen method, a backtest of every candidate
method against the naive baseline, and the forecast with low/high ranges, or returns
`status: "rejected"` with the reason (for example, not enough complete periods).
