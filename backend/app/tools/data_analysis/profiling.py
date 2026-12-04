"""Value normalisation, column type inference and the data-quality report.

All functions are deterministic and operate on the string frame produced
by ingest.py. Nothing here guesses silently: anything ambiguous or
invalid becomes an issue in the report.
"""

import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

REPORT_VERSION = 1

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")
_CURRENCY_RE = re.compile(r"(egp|l\.?e\.?|usd|eur|sar|aed|ج\.?\s?م\.?|جنيه(?:ا|ات)?|ريال|درهم|[$€£])", re.IGNORECASE)
_NUMBER_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")
_BOOL_VALUES = {"true", "false", "yes", "no", "نعم", "لا", "صح", "خطأ"}

# Candidate date formats, tried in order. Day-first is preferred for
# ambiguous dates because that is the convention in Egypt.
_DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y/%m/%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%m/%d/%Y",
    "%m-%d-%Y",
    "%m/%d/%Y %H:%M",
    "%d/%m/%y",
    "%m/%d/%y",
]


def normalise_number_text(value: str) -> str:
    text = value.translate(_DIGITS).strip()
    text = _CURRENCY_RE.sub("", text).replace(" ", "").replace(" ", "")
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    # "1,250.50" → "1250.50"; a lone comma with 1–2 trailing digits is a decimal comma.
    if "," in text and "." not in text and re.fullmatch(r"\d+,\d{1,2}", text):
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")
    if text.endswith("-") and _NUMBER_RE.match(text[:-1] or "x"):
        text = "-" + text[:-1]
    return ("-" + text) if negative and not text.startswith("-") else text


def to_numeric(series: pd.Series) -> pd.Series:
    """Parses a string series to floats. Unparseable values become NaN."""
    cleaned = series.dropna().astype(str).map(normalise_number_text)
    valid = cleaned.where(cleaned.str.match(_NUMBER_RE))
    out = pd.Series(np.nan, index=series.index, dtype="float64")
    out.loc[valid.index] = pd.to_numeric(valid, errors="coerce")
    return out


@dataclass
class DateParse:
    values: pd.Series
    fmt: str | None
    ambiguous: bool


def _try_formats(raw: pd.Series) -> list[tuple[str, int]]:
    """Returns (format, parsed_count) for each candidate format."""
    sample = raw.dropna().astype(str).str.strip().map(lambda s: s.translate(_DIGITS))
    results = []
    for fmt in _DATE_FORMATS:
        parsed = pd.to_datetime(sample, format=fmt, errors="coerce")
        results.append((fmt, int(parsed.notna().sum())))
    return results


def parse_dates(series: pd.Series, fmt: str | None = None) -> DateParse:
    text = series.dropna().astype(str).str.strip().map(lambda s: s.translate(_DIGITS))
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    if text.empty:
        return DateParse(out, None, False)
    ambiguous = False
    if fmt is None:
        scored = _try_formats(series)
        best_count = max(count for _, count in scored)
        if best_count == 0:
            return DateParse(out, None, False)
        best = [f for f, count in scored if count == best_count]
        fmt = best[0]
        # Both a day-first and a month-first format explain the data equally.
        ambiguous = any(f.startswith("%d") for f in best) and any(f.startswith("%m") for f in best)
    parsed = pd.to_datetime(text, format=fmt, errors="coerce")
    out.loc[parsed.index] = parsed
    return DateParse(out, fmt, ambiguous)


@dataclass
class ColumnProfile:
    position: int
    name: str
    inferred_type: str
    null_count: int
    distinct_count: int
    invalid_count: int
    sample_values: list[str]
    date_format: str | None = None
    date_ambiguous: bool = False
    stats: dict[str, Any] = field(default_factory=dict)


def _short(value: Any) -> str:
    text = str(value)
    return text if len(text) <= 40 else text[:39] + "…"


def profile_column(position: int, name: str, series: pd.Series) -> ColumnProfile:
    non_null = series.dropna()
    non_null = non_null[non_null.astype(str).str.strip() != ""]
    null_count = int(len(series) - len(non_null))
    distinct = int(non_null.nunique())
    samples = [_short(v) for v in non_null.drop_duplicates().head(5).tolist()]
    base = dict(position=position, name=name, null_count=null_count, distinct_count=distinct, sample_values=samples)
    if non_null.empty:
        return ColumnProfile(inferred_type="empty", invalid_count=0, **base)

    numeric = to_numeric(non_null)
    numeric_ok = int(numeric.notna().sum())
    if numeric_ok / len(non_null) >= 0.9:
        valid = numeric.dropna()
        stats = {
            "min": float(valid.min()),
            "max": float(valid.max()),
            "mean": float(valid.mean()),
            "negative_count": int((valid < 0).sum()),
        }
        return ColumnProfile(inferred_type="number", invalid_count=len(non_null) - numeric_ok, stats=stats, **base)

    dates = parse_dates(non_null)
    dates_ok = int(dates.values.notna().sum())
    if dates_ok / len(non_null) >= 0.9:
        valid = dates.values.dropna()
        stats = {"min": valid.min().date().isoformat(), "max": valid.max().date().isoformat()}
        return ColumnProfile(
            inferred_type="date",
            invalid_count=len(non_null) - dates_ok,
            date_format=dates.fmt,
            date_ambiguous=dates.ambiguous,
            stats=stats,
            **base,
        )

    lowered = set(non_null.astype(str).str.strip().str.lower().unique())
    if lowered <= _BOOL_VALUES:
        return ColumnProfile(inferred_type="boolean", invalid_count=0, **base)
    return ColumnProfile(inferred_type="text", invalid_count=0, **base)


def _issue(
    code: str, severity: str, column: str | None = None, count: int | None = None, examples: list[str] | None = None, **extra: Any
) -> dict[str, Any]:
    issue: dict[str, Any] = {"code": code, "severity": severity}
    if column is not None:
        issue["column"] = column
    if count is not None:
        issue["count"] = count
    if examples:
        issue["examples"] = examples
    issue.update(extra)
    return issue


def quality_report(frame: pd.DataFrame, notes: list[str] | None = None) -> tuple[dict[str, Any], list[ColumnProfile]]:
    rows = len(frame)
    profiles = [profile_column(i, str(col), frame[col]) for i, col in enumerate(frame.columns)]
    issues: list[dict[str, Any]] = []

    duplicates = int(frame.duplicated().sum())
    if duplicates:
        issues.append(_issue("duplicate_rows", "warning", count=duplicates, share=round(duplicates / rows, 4)))

    for p in profiles:
        series = frame[p.name]
        if p.inferred_type == "empty":
            issues.append(_issue("empty_column", "info", p.name, rows))
            continue
        if p.null_count:
            share = p.null_count / rows
            issues.append(
                _issue("missing_values", "warning" if share > 0.05 else "info", p.name, p.null_count, share=round(share, 4))
            )
        if p.inferred_type == "number":
            if p.invalid_count:
                numeric = to_numeric(series)
                bad = series[series.notna() & numeric.isna()]
                issues.append(
                    _issue("non_numeric_values", "warning", p.name, p.invalid_count, [_short(v) for v in bad.unique()[:3]])
                )
            if p.stats.get("negative_count"):
                issues.append(_issue("negative_values", "info", p.name, p.stats["negative_count"]))
            valid = to_numeric(series).dropna()
            if len(valid) >= 20:
                q1, q3 = np.percentile(valid, [25, 75])
                iqr = q3 - q1
                if iqr > 0:
                    extreme = valid[(valid > q3 + 5 * iqr) | (valid < q1 - 5 * iqr)]
                    if len(extreme):
                        issues.append(
                            _issue(
                                "extreme_values", "info", p.name, int(len(extreme)), [_short(v) for v in extreme.head(3).tolist()]
                            )
                        )
        if p.inferred_type == "date":
            if p.invalid_count:
                parsed = parse_dates(series, p.date_format).values
                bad = series[series.notna() & parsed.isna()]
                issues.append(
                    _issue("unparseable_dates", "warning", p.name, p.invalid_count, [_short(v) for v in bad.unique()[:3]])
                )
            if p.date_ambiguous:
                issues.append(_issue("ambiguous_date_format", "warning", p.name, assumed_format=p.date_format))
        if p.distinct_count == 1 and rows > 1:
            issues.append(_issue("constant_column", "info", p.name))

    severity_order = {"error": 0, "warning": 1, "info": 2}
    issues.sort(key=lambda i: (severity_order[i["severity"]], i["code"]))
    report = {
        "version": REPORT_VERSION,
        "row_count": rows,
        "column_count": len(profiles),
        "duplicate_rows": duplicates,
        "columns": [
            {
                "position": p.position,
                "name": p.name,
                "inferred_type": p.inferred_type,
                "null_count": p.null_count,
                "distinct_count": p.distinct_count,
                "invalid_count": p.invalid_count,
                "date_format": p.date_format,
                "stats": p.stats,
            }
            for p in profiles
        ],
        "issues": issues,
        "notes": notes or [],
    }
    return report, profiles
