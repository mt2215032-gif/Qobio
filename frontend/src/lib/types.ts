// Shapes returned by the Qubico API (see backend/app/schemas and services).
import type { Locale } from "./i18n";

export type User = { id: string; email: string; full_name: string; preferred_locale: Locale; created_at: string };

export type Page<T> = { items: T[]; total: number; limit: number; offset: number };

// ---------------------------------------------------------------- business
export type Industry = "retail" | "food" | "wholesale" | "services" | "ecommerce" | "manufacturing" | "other";
export type Workspace = {
  id: string;
  name: string;
  industry: Industry;
  currency: string;
  role: "owner" | "editor" | "viewer";
  created_at: string;
  dataset_count: number;
};

export type QualityIssue = {
  code: string;
  severity: "error" | "warning" | "info";
  column?: string;
  count?: number;
  examples?: string[];
  [key: string]: unknown;
};
export type ColumnInfo = {
  position: number;
  name: string;
  inferred_type: "date" | "number" | "text" | "boolean" | "empty";
  null_count: number;
  distinct_count: number;
  invalid_count: number;
  date_format: string | null;
  stats: Record<string, unknown>;
};
export type MappingSuggestion = {
  mapping: Record<string, string>;
  candidates: Record<string, { column: string; score: number }[]>;
  ambiguous_roles: string[];
  missing_requirements: string[];
  confident: boolean;
};
export type QualityReport = {
  row_count: number;
  column_count: number;
  duplicate_rows: number;
  columns: ColumnInfo[];
  issues: QualityIssue[];
  notes: string[];
  mapping_suggestion?: MappingSuggestion;
};
export type Dataset = {
  id: string;
  workspace_id: string;
  original_filename: string;
  file_format: "csv" | "xlsx";
  size_bytes: number;
  row_count: number;
  column_count: number;
  status: "needs_mapping" | "ready";
  column_mapping: Record<string, string>;
  mapping_confirmed_at: string | null;
  created_at: string;
  quality_report?: QualityReport;
};
export type Preview = { columns: string[]; rows: (string | null)[][]; total_rows: number };
export type MappingRoles = { roles: { key: string; types: string[] }[]; requirements: string[] };

export type Named = { name: string; revenue: number; share_pct?: number; rows?: number; units?: number };
export type OverviewResult = {
  status: "ok" | "no_usable_rows";
  currency: string;
  dataset: { id: string; filename: string };
  period: { start: string; end: string; days: number; granularity: "day" | "week" | "month" };
  totals: {
    revenue: number;
    transactions: number;
    transactions_basis: string;
    avg_transaction_value: number | null;
    avg_daily_revenue: number;
    rows_used: number;
    units?: number;
    products?: number;
  };
  by_period: { period: string; revenue: number; transactions: number; complete: boolean; units?: number }[];
  comparison:
    | { status: "ok"; current_period: string; previous_period: string; current_revenue: number; previous_revenue: number; change_pct: number | null }
    | { status: "not_enough_complete_periods"; complete_periods: number };
  by_weekday: { weekday: number; revenue: number; avg_per_day: number }[];
  products?: { count: number; top: Named[]; products_for_80pct_revenue: number };
  categories?: Named[];
  customers?: { count: number; repeat_customers: number; repeat_share_pct: number | null };
  profitability:
    | {
        status: "ok" | "partial";
        coverage_pct: number;
        revenue_covered: number;
        cost: number;
        gross_profit: number;
        gross_margin_pct: number | null;
        by_product: { name: string; revenue: number; cost: number; gross_profit: number; margin_pct: number | null }[];
        negative_margin_products: { name: string; gross_profit: number; revenue: number }[];
        net_profit: { status: string; reason: string };
      }
    | { status: "unavailable"; reason: string; required: string[]; net_profit: { status: string; reason: string } };
  inventory:
    | {
        status: "ok";
        weeks_observed: number;
        fast_movers: { name: string; units_per_week: number; active_weeks_pct: number }[];
        slow_movers: { name: string; units_per_week: number; days_since_last_sale: number; active_weeks_pct: number }[];
        method: string;
        stock?: {
          status: string;
          stockout_risk?: { name: string; stock_on_hand: number; days_of_cover: number | null; units_per_week?: number }[];
          excess_stock?: { name: string; stock_on_hand: number; days_of_cover: number | null }[];
          method?: string;
        };
      }
    | { status: "unavailable"; reason: string; [key: string]: unknown };
  data_notes: { rows_total: number; excluded: Record<string, number>; warnings: { code: string; count: number; explanation: string }[] };
  lineage: { columns: Record<string, string>; revenue_formula: string; cost_formula: string | null; period_granularity: string };
};
export type ForecastResult =
  | {
      status: "ok";
      currency: string;
      granularity: "week" | "month";
      history: { period: string; revenue: number }[];
      method: string;
      baseline_method: string;
      backtest: { holdout_periods: number; results: { method: string; mae: number; wape_pct: number | null }[] };
      forecast: { period: string; forecast: number; low: number; high: number }[];
      range_note: string;
      limitations: string[];
    }
  | {
      status: "rejected";
      reason: "insufficient_history" | "too_many_zero_periods" | string;
      granularity: "week" | "month";
      complete_periods?: number;
      required_periods?: number;
      explanation: string;
      currency?: string;
    };
export type ScenarioParams = {
  price_change_pct: number;
  volume_change_pct: number;
  unit_cost_change_pct: number;
  basis: "last_30_days" | "full_period";
  product: string | null;
};
export type ScenarioFigures = { revenue: number; cost?: number; gross_profit?: number; gross_margin_pct?: number | null };
export type ScenarioResult =
  | {
      status: "ok";
      currency: string;
      basis: { type: string; start: string; end: string; rows: number; product: string | null };
      assumptions: Record<string, number | boolean>;
      formulas: Record<string, string>;
      baseline: ScenarioFigures;
      scenario: ScenarioFigures;
      change: { revenue: number; revenue_pct: number | null; gross_profit?: number; gross_profit_pct?: number | null };
      break_even_volume_change_pct?: number | null;
      profit_unavailable_reason?: string;
      caveat: string;
    }
  | { status: "rejected"; reason: string };

type Rejected = { status: "rejected"; reason: string; explanation?: string; currency?: string; [key: string]: unknown };

export type CustomerSegment = {
  segment: "champions" | "loyal" | "new_or_occasional" | "at_risk" | "hibernating" | "regular";
  customers: number;
  share_pct: number | null;
  revenue: number;
  revenue_share_pct: number | null;
  median_recency_days: number | null;
  median_frequency: number | null;
};
export type LapsingEvaluation =
  | {
      status: "ok";
      cutoff: string;
      holdout_days: number;
      eligible_customers: number;
      flagged: number;
      did_not_return: number;
      base_rate_pct: number | null;
      precision_pct: number | null;
      recall_pct: number | null;
    }
  | { status: "not_evaluated"; reason: string; required_days?: number; days?: number; eligible?: number };
export type CustomersResult =
  | {
      status: "ok";
      currency: string;
      as_of: string;
      frequency_basis: "orders" | "purchase_days";
      totals: {
        customers: number;
        revenue: number;
        repeat_customers: number;
        repeat_share_pct: number | null;
        top_10pct_revenue_share_pct: number | null;
        rows_without_customer: number;
      };
      segments: CustomerSegment[];
      lapsing: {
        eligible_customers: number;
        overdue_customers: number;
        overdue_revenue: number;
        overdue_revenue_share_pct: number | null;
        top_overdue: {
          customer: string;
          segment: CustomerSegment["segment"];
          purchases: number;
          revenue: number;
          last_purchase: string;
          days_silent: number;
          usual_gap_days: number | null;
        }[];
        evaluation: LapsingEvaluation;
      };
    }
  | Rejected;

export type PairRule = {
  if_bought: string;
  also_bought: string;
  orders_together: number;
  support_pct: number;
  confidence_pct: number;
  baseline_pct: number;
  lift: number;
  holdout: { orders_with_first: number; confidence_pct: number | null; baseline_pct: number | null };
  holdout_verdict: "held_up" | "did_not_hold_up" | "too_few_holdout_orders";
  suggested_availability: "in_stock" | "out_of_stock" | "unknown" | "sold_recently" | "not_sold_recently";
};
export type AssociationsResult =
  | {
      status: "ok";
      currency: string;
      orders: number;
      multi_item_orders: number;
      multi_item_share_pct: number | null;
      avg_products_per_order: number;
      training_orders: number;
      holdout_orders: number;
      holdout_from: string | null;
      rules_found: number;
      rules: PairRule[];
      held_up: number;
      thresholds: { min_orders_together: number; min_lift: number };
    }
  | Rejected;

export type ReorderParams = {
  budget: number;
  horizon_days: number;
  objective: "gross_profit" | "revenue";
  min_coverage_pct: number;
};
export type ReorderLine = {
  product: string;
  order_units: number;
  need_units: number;
  unit_cost: number;
  unit_price: number;
  spend: number;
  stock: number;
  daily_demand: number;
  days_of_cover_after: number | null;
  expected_gross_profit: number;
  margin_per_unit: number;
  ran_out_recently: boolean;
};
type ReorderCommon = {
  currency: string;
  parameters: ReorderParams;
  excluded: Record<"no_recent_sales" | "stock_covers_horizon" | "missing_cost", { count: number; products: string[] }>;
  budget_to_cover_all_need?: number;
  budget_for_minimum_coverage?: number;
  solver?: { name: string; status: string; message: string };
};
export type ReorderResult =
  | (ReorderCommon & {
      status: "ok";
      solver_status: string;
      nothing_to_order: true;
      plan: [];
    })
  | (ReorderCommon & {
      status: "ok";
      solver_status: string;
      optimal: boolean;
      nothing_to_order: false;
      summary: {
        products_considered: number;
        products_ordered: number;
        units_ordered: number;
        need_units: number;
        need_covered_pct: number | null;
        spend: number;
        budget: number;
        budget_left: number;
        objective_value: number;
        expected_gross_profit: number;
        products_sold_at_or_below_cost: string[];
      };
      plan: ReorderLine[];
      budget_sensitivity: { budget: number; solver_status: string; objective_value: number | null; spend: number | null }[];
    })
  | (Rejected & Partial<ReorderCommon>);

export type AnalysisKind = "overview" | "forecast" | "scenario" | "customers" | "associations" | "reorder";
export type AnalysisRun<R = unknown> = {
  id: string;
  workspace_id: string;
  dataset_id: string;
  kind: AnalysisKind;
  status: "completed" | "failed" | "rejected";
  parameters: Record<string, unknown>;
  result: R;
  error_code: string | null;
  created_at: string;
  duration_ms: number | null;
};
export type AnalysisSummary = Pick<AnalysisRun, "id" | "dataset_id" | "kind" | "status" | "created_at">;
export type Recommendation = {
  id: string;
  analysis_run_id: string;
  code: string;
  title_en: string;
  title_ar: string;
  body_en: string;
  body_ar: string;
  evidence: Record<string, unknown>;
  status: "proposed" | "accepted" | "rejected" | "modified";
  owner_note: string | null;
  decided_at: string | null;
  created_at: string;
};

// ---------------------------------------------------------------- career
export type Resource = { title: string; url: string; provider: string; language: string; kind: string };
export type Role = { key: string; title_en: string; title_ar: string; summary_en: string; summary_ar: string; reviewed_on: string };
export type RoleDetail = Role & {
  requirements: {
    skill_key: string;
    name_en: string;
    name_ar: string;
    importance: number;
    target_level: number;
    rationale_en: string;
    rationale_ar: string;
    resources: Resource[];
  }[];
};
export type Skill = { key: string; name_en: string; name_ar: string; category: string };
export type MySkill = { skill_key: string; level: number; name_en?: string; name_ar?: string };
export type Profile = {
  education_level: string | null;
  field_of_study: string | null;
  target_role_key: string | null;
  experience_summary: string | null;
  interests: string[];
  preferred_industries: string[];
  learning_goals: string | null;
  english_level: string | null;
  work_preference: string | null;
  location: string | null;
  weekly_hours: number | null;
};
export type Gap = {
  role: { key: string; title_en: string; title_ar: string; reviewed_on: string };
  readiness_pct: number;
  readiness_formula: string;
  counts: { met: number; partial: number; missing: number };
  skills: {
    skill_key: string;
    name_en: string;
    name_ar: string;
    importance: number;
    target_level: number;
    current_level: number;
    gap: number;
    priority: number;
    status: "met" | "partial" | "missing";
    rationale_en: string;
    rationale_ar: string;
    resources: Resource[];
  }[];
  self_reported_skill_count: number;
  method_note: { en: string; ar: string };
};
export type PlanItem = {
  id: string;
  skill_key: string;
  name_en: string;
  name_ar: string;
  stage: number;
  position: number;
  milestone_en: string;
  milestone_ar: string;
  status: "todo" | "in_progress" | "done";
  note: string | null;
  completed_at: string | null;
  resources: Resource[];
};
export type Plan = {
  id: string;
  title: string;
  status: "active" | "paused" | "completed" | "archived";
  created_at: string;
  updated_at: string;
  role: { key: string; title_en: string; title_ar: string };
  progress: { done: number; total: number; pct: number };
  items: PlanItem[];
};
export type OpportunityKind = "job" | "internship" | "scholarship" | "training";
export type OpportunityStatus = "saved" | "applied" | "interviewing" | "offer" | "rejected" | "archived";
export type Opportunity = {
  id: string;
  title: string;
  organization: string;
  kind: OpportunityKind;
  source_url: string;
  location: string | null;
  deadline: string | null;
  eligibility: string | null;
  status: OpportunityStatus;
  notes: string | null;
  last_verified_on: string | null;
  created_at: string;
  updated_at: string;
  is_expired: boolean;
  days_to_deadline: number | null;
};
export type Progress = {
  has_profile: boolean;
  skills_reported: number;
  plan: Pick<Plan, "id" | "title" | "status" | "role" | "progress"> | null;
  next_items: PlanItem[];
  opportunities: { total: number; deadlines_within_14_days: Opportunity[]; expired_still_open: number };
};

// ---------------------------------------------------------------- assistant
export type SectionKind = "metrics" | "chart" | "table" | "list" | "skills_gap" | "plan" | "options" | "limitations" | "next_steps" | "text" | "forecast" | string;
export type Section = { kind: SectionKind; title: string; items: Record<string, unknown>[]; data: Record<string, unknown> };
export type AgentResponse = {
  intent: string;
  module: "business" | "career" | "platform";
  status: "completed" | "needs_input" | "failed";
  summary: string;
  summary_source: "llm" | "template";
  sections: Section[];
  verification: { status: "deterministic" | "verified" | "rejected_fallback" | "not_applicable"; checked_claims: number; unsupported_claims: string[]; note: string };
  steps: { step: string; status: "completed" | "skipped" | "failed" | "timeout"; duration_ms: number }[];
  workflow_id: string | null;
  error_code: string | null;
};
export type Conversation = { id: string; title: string; workspace_id: string | null; created_at: string; updated_at: string };
export type Message = { id: string; role: "user" | "assistant"; content: string; payload: AgentResponse | null; created_at: string };
export type ConversationDetail = Conversation & { messages: Message[] };
export type AssistantReply = { conversation: Conversation; user_message: Message; assistant_message: Message; response: AgentResponse };
export type Capabilities = {
  ai_provider: { provider: "none" | "anthropic" | "mock"; available: boolean; model?: string; note?: string };
  web_search: { available: boolean; note: string };
};
