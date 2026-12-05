import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { CustomersView } from "@/components/business/customers";
import { PairsView } from "@/components/business/pairs";
import { ReorderView } from "@/components/business/reorder";
import { I18nProvider } from "@/lib/i18n";
import type { AssociationsResult, CustomersResult, ReorderResult } from "@/lib/types";

const wrap = (ui: ReactNode, locale: "ar" | "en" = "en") => render(<I18nProvider locale={locale}>{ui}</I18nProvider>);

const excluded = { no_recent_sales: { count: 1, products: ["X"] }, stock_covers_horizon: { count: 2, products: [] }, missing_cost: { count: 0, products: [] } };

describe("customer view", () => {
  it("explains a missing customer column in Arabic instead of showing empty numbers", () => {
    wrap(<CustomersView result={{ status: "rejected", reason: "no_customer_column" } as CustomersResult} />, "ar");
    expect(screen.getByRole("status")).toHaveTextContent("مفيهوش عمود بيحدد العميل");
  });

  it("shows how the overdue rule performed and warns when it is no better than chance", () => {
    const result: CustomersResult = {
      status: "ok",
      currency: "EGP",
      as_of: "2026-05-31",
      frequency_basis: "orders",
      totals: { customers: 40, revenue: 1000, repeat_customers: 30, repeat_share_pct: 75, top_10pct_revenue_share_pct: 30, rows_without_customer: 0 },
      segments: [{ segment: "champions", customers: 10, share_pct: 25, revenue: 600, revenue_share_pct: 60, median_recency_days: 2, median_frequency: 9 }],
      lapsing: {
        eligible_customers: 30,
        overdue_customers: 0,
        overdue_revenue: 0,
        overdue_revenue_share_pct: 0,
        top_overdue: [],
        evaluation: { status: "ok", cutoff: "2026-04-01", holdout_days: 60, eligible_customers: 30, flagged: 5, did_not_return: 6, base_rate_pct: 20, precision_pct: 20, recall_pct: 16.7 },
      },
    };
    wrap(<CustomersView result={result} />);
    expect(screen.getByText("No regular customer is overdue.")).toBeInTheDocument();
    expect(screen.getByText(/no better than picking customers at random/)).toBeInTheDocument();
    expect(screen.getByRole("table", { name: "Segments" })).toHaveTextContent("Bought recently and often");
  });
});

describe("pairs view", () => {
  it("tells the owner why single-line invoices cannot be analysed", () => {
    const result = { status: "rejected", reason: "too_few_multi_item_orders", orders: 13352, multi_item_orders: 0, required_orders: 200, required_multi_item_orders: 50 } as AssociationsResult;
    wrap(<PairsView result={result} />);
    expect(screen.getByRole("status")).toHaveTextContent("Only 0 orders contain more than one product (at least 50 needed)");
  });

  it("labels pairs that did not hold up and out-of-stock suggestions", () => {
    const rule = (verdict: "held_up" | "did_not_hold_up", avail: "in_stock" | "out_of_stock", a: string) => ({
      if_bought: a,
      also_bought: "Sugar",
      orders_together: 40,
      support_pct: 4,
      confidence_pct: 60,
      baseline_pct: 20,
      lift: 3,
      holdout: { orders_with_first: 20, confidence_pct: 55, baseline_pct: 21 },
      holdout_verdict: verdict,
      suggested_availability: avail,
    });
    const result: AssociationsResult = {
      status: "ok",
      currency: "EGP",
      orders: 1000,
      multi_item_orders: 700,
      multi_item_share_pct: 70,
      avg_products_per_order: 2.4,
      training_orders: 800,
      holdout_orders: 200,
      holdout_from: "2026-03-01",
      rules_found: 2,
      rules: [rule("held_up", "in_stock", "Tea"), rule("did_not_hold_up", "out_of_stock", "Honey")],
      held_up: 1,
      thresholds: { min_orders_together: 10, min_lift: 1.2 },
    };
    wrap(<PairsView result={result} />);
    const table = screen.getByRole("table", { name: "Pairs" });
    expect(table).toHaveTextContent("Held up");
    expect(table).toHaveTextContent("Didn't hold up");
    expect(table).toHaveTextContent("Out of stock");
  });
});

describe("reorder view", () => {
  it("reports an infeasible minimum with the budget it would need", () => {
    const result = { status: "rejected", reason: "infeasible", currency: "EGP", budget_for_minimum_coverage: 23732, excluded, parameters: { budget: 5000, horizon_days: 30, objective: "gross_profit", min_coverage_pct: 50 } } as ReorderResult;
    wrap(<ReorderView result={result} />);
    expect(screen.getByRole("status")).toHaveTextContent("that needs 23,732 EGP");
  });

  it("shows the solver's proof of optimality and marks unfunded products", () => {
    const line = (product: string, units: number) => ({
      product,
      order_units: units,
      need_units: 10,
      unit_cost: 5,
      unit_price: 8,
      spend: units * 5,
      stock: 0,
      daily_demand: 1,
      days_of_cover_after: units,
      expected_gross_profit: units * 3,
      margin_per_unit: 3,
      ran_out_recently: product === "Oil",
    });
    const result: ReorderResult = {
      status: "ok",
      currency: "EGP",
      solver_status: "optimal",
      optimal: true,
      nothing_to_order: false,
      parameters: { budget: 50, horizon_days: 30, objective: "gross_profit", min_coverage_pct: 0 },
      excluded,
      budget_to_cover_all_need: 100,
      summary: { products_considered: 2, products_ordered: 1, units_ordered: 10, need_units: 20, need_covered_pct: 50, spend: 50, budget: 50, budget_left: 0, objective_value: 30, expected_gross_profit: 30, products_sold_at_or_below_cost: [] },
      plan: [line("Oil", 10), line("Rice", 0)],
      budget_sensitivity: [{ budget: 25, solver_status: "optimal", objective_value: 15, spend: 25 }],
    };
    wrap(<ReorderView result={result} />);
    expect(screen.getByText(/the solver proved no better plan exists/)).toBeInTheDocument();
    const plan = screen.getByRole("table", { name: "Suggested order" });
    expect(plan).toHaveTextContent("Not funded");
    expect(plan).toHaveTextContent("Ran out recently");
  });
});
