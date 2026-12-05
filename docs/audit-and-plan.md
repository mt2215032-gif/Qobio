# Audit against the unified master prompt, and implementation plan

Date: 2026-12-05. This compares the repository (as of commit `00c3818`) with the
"Qubico — Unified AI Platform" master prompt, section by section, and sets the order of work.
"Built" means implemented, wired to the UI and covered by tests. Nothing here is deployed.

## 1. Current state in one paragraph

One Next.js app (Arabic/English, RTL/LTR, light/dark) on one FastAPI backend and one PostgreSQL
database whose schema is plain SQL run by Alembic. There is one account system (session cookie +
CSRF), business workspaces with owner/editor/viewer roles enforced in the API, an assistant with a
rule-first router and an orchestrator that runs deterministic tools and lets the LLM explain only
(numbers in LLM text are checked against tool output). Business: CSV/XLSX upload, profiling,
data-quality report, column mapping with confirmation, sales/profit/inventory metrics, backtested
revenue forecast against a naive baseline, what-if price/volume/cost arithmetic, rule-based
recommendations with accept/reject. Career: profile, self-rated skills vs five roles, gap analysis,
learning plan with milestones, saved opportunities (user-entered, never invented), curated resources.

## 2. Gap analysis (prompt section → status)

| § | Requirement | Status | Gap |
|---|---|---|---|
| 1–2 | One app, one auth, one design system, AR/EN | **Built** | Account "primary use case" choice exists only as dashboard shortcuts |
| 3 | Orchestrator: intent → tools → verify → explain | **Built** | Single-agent per request; no multi-agent plan for compound questions ("improve profit next month") |
| 4A/B/F | Skills assessment, roadmap, progress | **Built** | Self-rated only (the UI says so) |
| 4C | CV and portfolio assistance | **Missing** | Assistant says "not available yet" |
| 4D | Interview practice | **Missing** | Same |
| 4E | Opportunity discovery | Partial | User-entered only; no authorised source connected |
| 5A | Import, profiling, quality, mapping, preserve original | **Built** | One dataset type (sales lines); no products/customers/leads/returns files; first Excel sheet only; no dataset versioning beyond file hash |
| 5B | Sales and financial analytics | Mostly built | No branch/channel role; no return-rate metric; no filters or comparison-period picker |
| 5C | Natural-language analyst | Partial | Fixed question types (overview, profit, inventory, forecast, what-if, quality); cannot answer "which customers stopped buying" or "what sells together" |
| 6A | Lead scoring | **Missing** | No lead dataset type |
| 6B | Cross-sell / associations | **Missing** | Order id is mapped but never used for baskets |
| 6C | Churn / retention | **Missing** | Customer column is mapped but only repeat share is computed |
| 6D | Demand forecasting | Built (revenue) | Revenue only, not per product; no stockout-aware demand |
| 6E | Pricing | Partial | What-if arithmetic with explicit assumptions; no elasticity estimate (correctly not claimed) |
| 7 | Operations Research | **Missing** | No solver anywhere |
| 8 | Segmentation (RFM first) | **Missing** | — |
| 9 | Unified dashboard sections | Partial | Data, Analysis, Forecast, What-if tabs; no Customers, Associations, Optimization, Reports |
| 9 | Exportable reports | **Missing** | Only account JSON export |
| 10 | Eight business agents | Partial | Analyst, forecasting, scenario, quality exist as agent workflows; customer, recommendation, OR, reporting do not |
| 11 | Background jobs | Not needed yet | Analyses run in < 2 s on the 13k-row demo; revisit with model training |
| 12–13 | ML lifecycle, model-specific evaluation | Partial | Forecast backtest only; no model registry (none needed until a trained model exists) |
| 14 | Tenant isolation, constraints, audit | **Built** | Tested cross-workspace access; no row-level security in PostgreSQL |
| 15 | Security / privacy | **Built** | No workspace invites (roles exist but only owners can be members) |
| 16 | Design system, Arabic first | **Built** | No automated accessibility audit |
| 19 | Acceptance tests | Built for what exists | Live LLM and resource links unverified (no network/credentials here) |

## 3. Priorities

Ordered by value to an Egyptian small business owner × feasibility with the data they actually
have × honesty (each item must have a baseline, an evaluation and a clear "not enough data" path).

**P1: this iteration**

1. **Customer intelligence (§6C, §8).** RFM segmentation with transparent rules, plus a
   "lapsing" baseline that compares each customer's silence with their own usual gap between
   purchases. The baseline is evaluated on a time-ordered holdout (flag at a past cutoff, check
   who actually came back), and its precision/recall is reported next to the base rate. No
   churn probability is claimed.
2. **Product associations (§6B).** Pairs bought in the same order with support, confidence and
   lift, minimum-evidence thresholds, a time-ordered holdout check of each rule, and stock or
   recent-sales status so an unavailable product is never suggested as if in stock.
3. **Reorder optimisation (§7).** An integer program (HiGHS via SciPy): choose order quantities
   within a budget to maximise expected gross profit (or revenue) from demand that would otherwise
   be unmet, with an optional minimum-coverage constraint. Solver status is checked, infeasibility
   is reported with the budget that would be needed, the solution is re-verified independently,
   and budget sensitivity is shown.
4. Assistant routing and UI tabs for all three; Arabic and English; tests and evals.
5. A second synthetic demo file with customers and multi-line orders so these features can be tried.

**P2: next**

- Report export (printable HTML/PDF of an analysis, with the same figures).
- Workspace invites (owner adds editor/viewer by email; acceptance; audit events).
- Per-product demand forecast feeding the reorder optimiser instead of the 28-day average.
- Filters (date range, category) and a comparison-period picker on the overview.
- CV assistant (structured CV from the career profile, never adding unstated facts) and
  interview practice (role-specific questions + rubric-based feedback). Both need the live LLM.

**P3: later, when data exists**

- Lead dataset type and lead scoring (baseline by source/stage conversion rates; a classifier only
  with enough labelled outcomes; PR-AUC and calibration).
- Price-response estimation when price variation exists in the history.
- Multi-agent plans for compound questions; reporting agent.
- Background workers and a model registry once trained models exist.
- Integrations (POS, e-commerce) and opportunity sources.

## 4. Status after this iteration (2026-12-05)

P1 is built, wired to the UI and the assistant, and tested:

| Feature | Backend | Assistant intent | UI tab | Evidence |
|---|---|---|---|---|
| Customer segments + overdue rule | `tools/data_analysis/customers.py` | `customer_analysis` | Customers | On the orders demo the rule's precision is 58.9% against a 21.1% base rate (time-ordered check) |
| Products bought together | `tools/data_analysis/associations.py` | `product_associations` | Bought together | The three planted pairs are found and hold up on the latest 20% of orders; weak pairs are labelled "didn't hold up" |
| Reorder optimisation | `tools/data_analysis/reorder.py` (HiGHS) | `reorder_plan` | Reorder plan | Objective equals a brute-force optimum on small cases; infeasible minimums report the budget needed |

New dependency: SciPy, for its HiGHS MILP solver and solver status reporting. No other library
was added; RFM and pair counting need only pandas.

**Open decision (owner of the product):** a workspace *viewer* can start analyses through the API
and the assistant, which stores analysis runs and proposed recommendations, while the UI hides
the run buttons from viewers. This was already true before this iteration. Either treat running an
analysis as a read (and show the buttons to viewers) or require editor rights in the service layer
and have the assistant offer the latest stored result to viewers instead. Until decided, the
existing behaviour is kept.

## 5. Rules kept for every new feature

- Deterministic Python computes every number; the LLM may only explain stored results.
- Each analysis states which columns it needs and refuses clearly when they are missing.
- Each predictive or heuristic output carries its method, its evaluation (or "not evaluated") and
  its limitations in both languages.
- New analysis kinds are stored as `analysis_runs` rows (one SQL migration widens the kind check),
  so history, permissions and deletion keep working unchanged.
