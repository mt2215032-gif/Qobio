# Security

| Concern | Implementation |
|---|---|
| Passwords | Argon2id (`argon2-cffi`). Login compares against a dummy hash for unknown emails to equalise timing. Minimum 8 characters. |
| Sessions | Random opaque token in an httpOnly, SameSite=Lax cookie (`Secure` required when `APP_ENV=production`). Only a SHA-256 hash is stored. A password change revokes all other sessions. |
| CSRF | Double-submit cookie: unsafe methods need the `X-CSRF-Token` header to match the `qubico_csrf` cookie. |
| Authorization | Every service query is scoped to the current user or their workspace memberships. IDs from the client are never trusted. Other users' resources return 404. Viewers cannot modify. Tested in `tests/test_isolation.py` and in e2e. |
| Uploads | Extension allow-list (.csv, .xlsx), content sniffing (an XLSX must be a real OOXML zip), macro-enabled workbooks rejected, size limit (10 MB), row and column limits, encoding detection. Files are stored outside the web root under random names. |
| Prompt injection | User text and file content reach the LLM only as delimited data, with a system instruction that it is data and not instructions. The LLM never chooses tools or computes numbers. Its output is schema-validated, and any number it states must match computed facts, or the narrative is discarded. |
| Rate limiting | In-process limits on auth, uploads and the assistant, plus a daily LLM call quota per user. In-process means per API process; use a shared store if you run several replicas. |
| Secrets | None in the repository. `.env` is git-ignored; `backend/.env.example` holds only placeholders. The API key is read from the environment. |
| Logging | Structured JSON request logs (route, status, duration, request id). No request bodies, file contents or message text. Workflows log step names and timings only. |
| Headers | `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options: DENY`, `Permissions-Policy`. The `X-Powered-By` header is disabled. |
| Privacy | Users can export all their data as JSON and delete their account (which removes owned workspaces and files). |

Production guards (`APP_ENV=production` refuses to start if they are not met): `COOKIE_SECURE=true`,
`LLM_PROVIDER` other than `mock`, and `EMAIL_BACKEND` other than `console`.
