"""Correctness of the deterministic analysis engine on small, hand-computed data."""

import numpy as np
import pandas as pd
import pytest

from app.tools.data_analysis import forecasting, mapping, metrics, profiling, scenario


def frame(rows: list[list], header: list[str]) -> pd.DataFrame:
    return pd.DataFrame([[None if v is None else str(v) for v in r] for r in rows], columns=header)


# --------------------------------------------------------------------- numbers & dates
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1,250.50", 1250.5),
        ("١٢٠", 120.0),
        ("١٬٢٥٠٫٥", 1250.5),
        ("EGP 99", 99.0),
        ("99 ج.م", 99.0),
        ("(20)", -20.0),
        ("20-", -20.0),
        ("12,5", 12.5),
        ("$1,000", 1000.0),
        ("abc", None),
        ("", None),
    ],
)
def test_number_normalisation(raw, expected):
    value = profiling.to_numeric(pd.Series([raw])).iloc[0]
    assert np.isnan(value) if expected is None else value == expected, raw


def test_day_first_dates_are_preferred_and_ambiguity_flagged():
    parsed = profiling.parse_dates(pd.Series(["01/02/2024", "03/04/2024"]))
    assert parsed.fmt == "%d/%m/%Y" and parsed.ambiguous
    assert parsed.values.iloc[0] == pd.Timestamp("2024-02-01")
    unambiguous = profiling.parse_dates(pd.Series(["25/02/2024", "03/04/2024"]))
    assert not unambiguous.ambiguous and unambiguous.values.iloc[0] == pd.Timestamp("2024-02-25")


def test_column_profiles():
    df = frame([[f"2024-01-{d:02d}", d, "Tea"] for d in range(1, 11)], ["d", "n", "t"])
    _, profiles = profiling.quality_report(df)
    assert [p.inferred_type for p in profiles] == ["date", "number", "text"]
    assert profiles[1].stats["max"] == 10


# --------------------------------------------------------------------- mapping
def test_mapping_suggestion_arabic_and_english():
    df = pd.DataFrame(
        {
            "التاريخ": ["2024-01-01"] * 3,
            "اسم المنتج": ["شاي", "أرز", "سكر"],
            "الكمية": ["1", "2", "3"],
            "سعر الوحدة": ["10", "20", "30"],
        }
    )
    report, _ = profiling.quality_report(df)
    suggestion = mapping.suggest_mapping(report["columns"])
    assert suggestion["mapping"] == {"date": "التاريخ", "product": "اسم المنتج", "quantity": "الكمية", "unit_price": "سعر الوحدة"}
    assert mapping.missing_requirements(suggestion["mapping"]) == []
    assert mapping.missing_requirements({"date": "x"})


# --------------------------------------------------------------------- overview & profit
SMALL = [
    # date,        product, qty, price, unit_cost
    ["2024-03-01", "Tea", 2, 50, 30],
    ["2024-03-01", "Rice", 1, 100, 110],
    ["2024-03-02", "Tea", 3, 50, 30],
    ["bad-date", "Tea", 1, 50, 30],
    ["2024-03-03", "Sugar", "n/a", 20, 10],
]
SMALL_MAP = {"date": "date", "product": "product", "quantity": "qty", "unit_price": "price", "unit_cost": "cost"}


def test_overview_totals_exclusions_and_derived_revenue():
    prep = metrics.prepare(frame(SMALL, ["date", "product", "qty", "price", "cost"]), SMALL_MAP)
    assert prep.revenue_source == "quantity_x_unit_price"
    assert prep.excluded == {"invalid_date": 1, "invalid_revenue": 1}
    result = metrics.compute_overview(prep)
    # 2*50 + 1*100 + 3*50 = 350 over 2 days (01→02 March)
    assert result["totals"]["revenue"] == 350.0
    assert result["totals"]["rows_used"] == 3
    assert result["period"]["days"] == 2 and result["totals"]["avg_daily_revenue"] == 175.0
    top = {p["name"]: p["revenue"] for p in result["products"]["top"]}
    assert top == {"Tea": 250.0, "Rice": 100.0}

    profit = result["profitability"]
    # cost = 2*30 + 1*110 + 3*30 = 260 → gross 90
    assert profit["cost"] == 260.0 and profit["gross_profit"] == 90.0
    assert profit["gross_margin_pct"] == pytest.approx(25.7, abs=0.05)
    assert [p["name"] for p in profit["negative_margin_products"]] == ["Rice"]
    assert profit["net_profit"]["status"] == "not_computable"


def test_no_cost_data_means_no_profit_figure():
    rows = [["2024-03-01", "Tea", 100], ["2024-03-02", "Rice", 50]]
    prep = metrics.prepare(frame(rows, ["date", "product", "total"]), {"date": "date", "product": "product", "revenue": "total"})
    profit = metrics.compute_overview(prep)["profitability"]
    assert profit["status"] == "unavailable" and profit["reason"] == "no_cost_column"
    assert "gross_profit" not in profit


def test_weekly_comparison_uses_complete_periods_only():
    # 5 full Saturday-start weeks + a partial final week.
    start = pd.Timestamp("2024-01-06")  # Saturday
    rows = [[(start + pd.Timedelta(days=i)).date().isoformat(), 10 * (1 + i // 7)] for i in range(38)]
    prep = metrics.prepare(frame(rows, ["date", "total"]), {"date": "date", "revenue": "total"})
    result = metrics.compute_overview(prep)
    assert result["period"]["granularity"] == "week"
    assert result["by_period"][-1]["complete"] is False
    cmp = result["comparison"]
    assert cmp["current_revenue"] == 350.0 and cmp["previous_revenue"] == 280.0 and cmp["change_pct"] == 25.0


# --------------------------------------------------------------------- forecasting
def _weekly(values: list[float]) -> metrics.Prepared:
    start = pd.Timestamp("2023-01-07")  # Saturday
    rows = []
    for w, v in enumerate(values):
        for d in range(7):
            rows.append([(start + pd.Timedelta(days=7 * w + d)).date().isoformat(), v / 7])
    return metrics.prepare(frame(rows, ["date", "total"]), {"date": "date", "revenue": "total"})


def test_forecast_rejects_short_history():
    result = forecasting.forecast_revenue(_weekly([100.0] * 10))
    assert result["status"] == "rejected" and result["reason"] == "insufficient_history"
    assert result["complete_periods"] == 10 and result["required_periods"] == 16


def test_forecast_rejects_mostly_zero_series():
    result = forecasting.forecast_revenue(_weekly([0.0] * 14 + [70.0] * 6))
    assert result["reason"] == "too_many_zero_periods"


def test_forecast_prefers_trend_on_linear_data_and_reports_backtest():
    values = [100.0 + 10 * i for i in range(24)]
    result = forecasting.forecast_revenue(_weekly(values))
    assert result["status"] == "ok" and result["method"] == "linear_trend"
    methods = {b["method"]: b["wape_pct"] for b in result["backtest"]["results"]}
    assert methods["linear_trend"] == pytest.approx(0.0, abs=0.01)
    assert methods["naive"] > 0
    assert [round(p["forecast"]) for p in result["forecast"]] == [340, 350, 360, 370]
    assert all(p["low"] <= p["forecast"] <= p["high"] for p in result["forecast"])


def test_forecast_keeps_naive_on_flat_data():
    result = forecasting.forecast_revenue(_weekly([140.0] * 20))
    assert result["method"] == "naive"
    assert all(p["forecast"] == 140.0 for p in result["forecast"])


# --------------------------------------------------------------------- scenarios
def _scenario_prep():
    rows = [["2024-03-01", "Tea", 10, 10, 6], ["2024-03-02", "Rice", 5, 20, 12]]
    return metrics.prepare(frame(rows, ["date", "product", "qty", "price", "cost"]), SMALL_MAP)


def test_scenario_arithmetic():
    # revenue 200, cost 120, gross 80
    result = scenario.run_scenario(
        _scenario_prep(), scenario.ScenarioInput(price_change_pct=10, volume_change_pct=-5, basis="full_period")
    )
    assert result["baseline"] == {"revenue": 200.0, "cost": 120.0, "gross_profit": 80.0, "gross_margin_pct": 40.0}
    # 200*1.1*0.95 = 209 ; 120*0.95 = 114 ; gross 95
    assert result["scenario"]["revenue"] == 209.0 and result["scenario"]["cost"] == 114.0
    assert result["change"]["gross_profit"] == 15.0
    assert "break_even_volume_change_pct" not in result  # only when volume change is 0


def test_scenario_break_even_volume():
    result = scenario.run_scenario(_scenario_prep(), scenario.ScenarioInput(price_change_pct=10, basis="full_period"))
    # gross 80 / (220 - 120) - 1 = -20%
    assert result["break_even_volume_change_pct"] == -20.0


def test_scenario_for_one_product_and_missing_product():
    result = scenario.run_scenario(
        _scenario_prep(), scenario.ScenarioInput(price_change_pct=0, volume_change_pct=10, product="Tea", basis="full_period")
    )
    assert result["baseline"]["revenue"] == 100.0 and result["scenario"]["revenue"] == 110.0
    missing = scenario.run_scenario(_scenario_prep(), scenario.ScenarioInput(product="Coffee", basis="full_period"))
    assert missing["status"] == "rejected"


def test_scenario_input_bounds():
    with pytest.raises(ValueError):
        scenario.ScenarioInput(price_change_pct=500)
