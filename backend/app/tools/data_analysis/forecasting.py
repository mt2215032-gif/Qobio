"""Revenue forecasting with a baseline-first, backtested approach.

Method
  1. Aggregate revenue per complete period (week or month), missing periods = 0.
  2. Refuse to forecast if there are too few complete periods.
  3. Hold out the last `horizon` periods. Fit each candidate only on data
     before the holdout (no leakage) and measure WAPE on the holdout.
  4. Candidates: naive (last value, the baseline), moving average,
     seasonal naive (when ≥ 2 full seasons exist) and linear trend.
     A candidate other than the baseline is chosen only if it beats the
     baseline's backtest error.
  5. Refit the chosen method on all data and forecast `horizon` periods with
     an approximate range from the backtest errors.

Simple statistical methods are used deliberately: with the short, noisy
histories small shops have, they are hard to beat and easy to explain.
"""

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from app.tools.data_analysis.metrics import Prepared, money, period_label, revenue_series

MIN_PERIODS = {"week": 16, "month": 12}
HORIZON = {"week": 4, "month": 3}
SEASON = {"week": 52, "month": 12}


def _naive(train: np.ndarray, h: int) -> np.ndarray:
    return np.repeat(train[-1], h)


def _moving_average(train: np.ndarray, h: int, k: int = 4) -> np.ndarray:
    return np.repeat(train[-k:].mean(), h)


def _linear_trend(train: np.ndarray, h: int) -> np.ndarray:
    x = np.arange(len(train))
    slope, intercept = np.polyfit(x, train, 1)
    future = np.arange(len(train), len(train) + h)
    return np.maximum(intercept + slope * future, 0.0)


def _seasonal_naive(season: int) -> Callable[[np.ndarray, int], np.ndarray]:
    def model(train: np.ndarray, h: int) -> np.ndarray:
        return np.array([train[len(train) - season + (i % season)] for i in range(h)])

    return model


def wape(actual: np.ndarray, predicted: np.ndarray) -> float | None:
    denom = np.abs(actual).sum()
    if denom == 0:
        return None
    return float(np.abs(actual - predicted).sum() / denom)


def forecast_revenue(prep: Prepared) -> dict[str, Any]:
    df = prep.frame
    span_days = int((df["date"].max().normalize() - df["date"].min().normalize()).days) + 1
    # Monthly needs a year of history to have 12 points; otherwise use weeks.
    granularity = "month" if span_days >= 365 else "week"
    series = revenue_series(prep, granularity)
    complete = series[series["complete"]].reset_index(drop=True)
    n, needed = len(complete), MIN_PERIODS[granularity]
    if n < needed:
        return {
            "status": "rejected",
            "reason": "insufficient_history",
            "granularity": granularity,
            "complete_periods": n,
            "required_periods": needed,
            "explanation": f"A forecast needs at least {needed} complete {granularity}s of sales; the data has {n}.",
        }

    y = complete["revenue"].to_numpy(dtype=float)
    if (y == 0).mean() > 0.5:
        return {
            "status": "rejected",
            "reason": "too_many_zero_periods",
            "granularity": granularity,
            "explanation": "More than half of the periods have no sales, so a revenue forecast would not be reliable.",
        }

    h = HORIZON[granularity]
    train, test = y[:-h], y[-h:]
    candidates: dict[str, Callable[[np.ndarray, int], np.ndarray]] = {
        "naive": _naive,
        "moving_average_4": _moving_average,
        "linear_trend": _linear_trend,
    }
    season = SEASON[granularity]
    if len(train) >= 2 * season:
        candidates["seasonal_naive"] = _seasonal_naive(season)

    backtest = []
    for name, model in candidates.items():
        predicted = model(train, h)
        backtest.append({"method": name, "wape": wape(test, predicted), "mae": money(np.abs(test - predicted).mean())})
    baseline = next(b for b in backtest if b["method"] == "naive")
    scored = [b for b in backtest if b["wape"] is not None]
    best = min(scored, key=lambda b: b["wape"]) if scored else baseline
    if best["method"] != "naive" and baseline["wape"] is not None and best["wape"] >= baseline["wape"]:
        best = baseline

    model = candidates[best["method"]]
    in_sample_errors = test - model(train, h)
    rmse = float(np.sqrt(np.mean(in_sample_errors**2)))
    point = model(y, h)
    last_start = complete["start"].iloc[-1]
    step = pd.DateOffset(months=1) if granularity == "month" else pd.Timedelta(days=7)
    points = []
    for i, value in enumerate(point, start=1):
        spread = 1.28 * rmse * np.sqrt(i)  # ≈80% range if future errors resemble the backtest
        points.append(
            {
                "period": period_label(last_start + step * i, granularity),
                "forecast": money(value),
                "low": money(max(value - spread, 0.0)),
                "high": money(value + spread),
            }
        )

    for b in backtest:
        b["wape_pct"] = None if b["wape"] is None else round(100 * b["wape"], 1)
        del b["wape"]
    return {
        "status": "ok",
        "granularity": granularity,
        "history": [
            {"period": period_label(s, granularity), "revenue": money(v)} for s, v in zip(complete["start"], y, strict=True)
        ],
        "method": best["method"],
        "baseline_method": "naive",
        "backtest": {"holdout_periods": h, "results": backtest},
        "forecast": points,
        "range_note": "The low–high range is approximate (about 80%), based on errors in the backtest. "
        "It assumes the coming periods behave like the recent past.",
        "limitations": [
            "Forecasts use past revenue only; they do not know about promotions, price changes, holidays "
            "such as Ramadan, or market shocks unless those repeat in the history.",
            "Treat the forecast as a planning estimate, not a guaranteed outcome.",
        ],
    }
