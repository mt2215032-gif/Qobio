"""Verification agent: checks generated text against computed evidence.

It verifies what can be checked mechanically:
  * every number in an AI-written explanation must match a number in the
    evidence (within rounding), and
  * the text must not contain links (the writer has no browsing tool).
It does not, and cannot, judge whether reasoning is wise; the response
says which checks were run.
"""

import math
import re
from typing import Any

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")
_NUMBER = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?")
_SCALE = re.compile(r"^\s*(million|مليون|m\b|thousand|ألف|الف|k\b)", re.IGNORECASE)
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)


def collect_numbers(value: Any, out: set[float] | None = None) -> set[float]:
    out = set() if out is None else out
    if isinstance(value, bool):
        return out
    if isinstance(value, (int, float)):
        if math.isfinite(value):
            out.add(float(value))
            out.add(abs(float(value)))
    elif isinstance(value, dict):
        for v in value.values():
            collect_numbers(v, out)
    elif isinstance(value, (list, tuple)):
        for v in value:
            collect_numbers(v, out)
    elif isinstance(value, str):
        # Period labels such as "2026-11" contribute their numbers.
        for part in re.findall(r"\d+(?:\.\d+)?", value):
            out.add(float(part))
    return out


def extract_claims(text: str) -> list[tuple[str, float]]:
    normalised = text.translate(_DIGITS)
    claims = []
    for match in _NUMBER.finditer(normalised):
        raw = match.group(0)
        value = float(raw.replace(",", ""))
        tail = normalised[match.end() : match.end() + 12]
        scale = _SCALE.match(tail)
        if scale:
            word = scale.group(1).lower()
            value *= 1_000_000 if word in ("million", "مليون", "m") else 1_000
        claims.append((raw, value))
    return claims


def _supported(value: float, allowed: set[float]) -> bool:
    if abs(value) <= 10 and float(value).is_integer():
        return True  # small counts ("3 products", "top 5") are not financial claims
    for a in allowed:
        tolerance = max(0.051, 0.005 * abs(a))  # rounding to 1 decimal or to 0.5%
        if abs(value - a) <= tolerance:
            return True
    return False


def verify_text(text: str, evidence: Any) -> dict[str, Any]:
    allowed = collect_numbers(evidence)
    claims = extract_claims(text)
    unsupported = [raw for raw, value in claims if not _supported(value, allowed)]
    has_link = bool(_URL.search(text))
    return {
        "ok": not unsupported and not has_link,
        "checked_claims": len(claims),
        "unsupported_claims": unsupported + (["<link>"] if has_link else []),
    }
