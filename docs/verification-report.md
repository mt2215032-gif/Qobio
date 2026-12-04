# Verification report

Date: 2026-12-04. Everything below was run in the development container unless stated otherwise.
**Nothing has been deployed.**

## 1. Tested and passing

| Check | Result |
|---|---|
| Backend tests (`pytest`, PostgreSQL 16) | **126 passed**, 0 failed, 0 skipped |
| Backend lint and format (`ruff check`, `ruff format --check`) | clean |
| Offline AI evals | routing 1.000, scenario extraction 1.000, verifier 1.000, calculations on the golden file 1.000 |
| Frontend type check (`tsc --noEmit`) and lint (`eslint`) | clean |
| Frontend unit tests (vitest) | **31 passed** |
| Production build (`next build`) | succeeds; 13 routes |
| End-to-end (Playwright, Chromium) against `next start` + uvicorn | **11 passed** (8 desktop, 3 on Pixel 7 emulation) |
| Docker: images built, `docker compose up`, e2e suite run against the containers | **11 passed**; migrations applied in the fresh database (revision 0002, 24 tables + `alembic_version`) |
| Chart palette (light and dark) | all validator checks pass (worst CVD ΔE 11.0 light, 10.4 dark) |
| Manual visual review (screenshots) | landing, dashboard, assistant, career, business data, analysis, forecast, what-if, file details, settings; Arabic and English; light and dark; desktop and phone width |

Docker note: this container's network proxy uses its own TLS certificate. To build here, the
images were built from a scratch copy of the Dockerfiles with only that CA certificate added.
The committed Dockerfiles do not contain it. Both images were also rebuilt from a clean
`git archive` of the committed tree (with the same CA-only addition), which caught and fixed a
missing `frontend/public` directory. Building on a normal network, with no CA addition, was not run here.

## 2. Problems found and fixed during verification

- **English could never be rendered on the server.** `layout.tsx` imported the locale cookie name
  from a client module, so on the server it was not a string. Pure i18n helpers moved to
  `lib/i18n/core.ts`.
- **The 404 page crashed** (it called a client-only function on the server). Same fix.
- **Lists unmounted on every background reload,** losing in-progress state (for example, the
  upload confirmation). `useApi` now separates `loading` (nothing to show) from `refreshing`.
- **Failed deletions failed silently** (unhandled promise rejection). The confirm button now shows the error.
- **`*_not_found` errors showed "Something went wrong".** They now show a not-found message.
- **Signed percentages rendered reversed in Arabic** ("%4.5+"). Numbers now use LTR isolates.
- **Charts scaled their text** in narrow cards and on phones. They now draw at the container's real width.
- **The assistant showed an empty "Recommendations" heading** when none fired. Empty sections are now hidden.
- **The business panel said "Run an analysis"** after an analysis that produced no recommendations. It now says no thresholds were crossed.
- **English backend notes appeared inside the Arabic UI** (forecast range and limitations,
  scenario caveat, data warnings, search note). They are now translated in the frontend.
- **Uploaded files directory (`backend/var/`) was not git-ignored.** Fixed.

## 3. Not tested (no credentials or not possible here)

- **Live LLM explanations** (`LLM_PROVIDER=anthropic`). The path is tested with the mock
  provider and failure injection, but no real model call was made: no credentials here.
  `python -m evals.run_evals --live` is the check to run once a key is available.
- **Learning-resource links** (25 curated URLs). `scripts/check_resource_links.py` exists, but
  outbound requests were blocked here, so every link is **unverified**. Run it before launch.
- **Password-reset email delivery.** There is no SMTP sender. In development the link is written
  to the server log, and in production the feature must be disabled.
- Real phones, screen readers, an automated accessibility audit (for example axe), performance and
  load testing, and browsers other than Chromium.
- The Docker build on a normal network (see the note above).

## 4. Not implemented (MVP scope gaps)

- **CV assistant** and **interview practice**: the assistant recognises these requests and
  honestly answers that the feature is not available yet, then points to skills-gap and
  opportunities. Neither feature exists.
- **Opportunity search**: no search provider is connected. Qubico never invents listings; users
  add opportunities themselves, with the official link.
- **Workspace sharing**: owner/editor/viewer roles are enforced by the API, but there is no way to
  invite a member yet. Every workspace has just its owner.
- **Email sending** of any kind (see above).
- **Net profit**: deliberately not computed, because a sales file has no operating expenses. Only gross profit is shown.
- **Excel**: only the first sheet is read.
- **Rate limiting** is in-process, so it is not shared between several API replicas.

## 5. Known limitations of what is built

- Routing evals were partly written while the rules were being tuned, so 1.0 accuracy overstates
  performance on unseen wording.
- The forecast assumes the near future behaves like the recent past. It knows nothing about
  promotions or Ramadan unless they appear in the history. The UI says so next to every forecast.
- Readiness percentages come from self-rated skills and are not a hiring prediction. The UI says so.
- The demo dataset (`backend/demo/demo_sales_synthetic.csv`) is synthetic and generated from a
  fixed seed. It is not real business data.
