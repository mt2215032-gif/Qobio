"""Extracts what-if assumptions (price / volume / cost % changes) from text.

Deterministic on purpose: a misread percentage would silently change a
financial result, so anything not clearly stated is left out and the user
is asked to fill the scenario form instead.
"""

import re

from app.tools.data_analysis.mapping import normalise_name

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫", "01234567890123456789.")
_PCT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|٪|percent|في الميه|في الميا|بالميه)")
_SUBJECTS = {
    "price_change_pct": ["price", "prices", "سعر", "السعر", "الاسعار", "اسعار", "غليت", "خصم", "discount"],
    "unit_cost_change_pct": ["cost", "costs", "تكلفه", "التكلفه", "التكاليف", "تكاليف", "سعر الشراء", "المورد"],
    "volume_change_pct": [
        "volume",
        "units",
        "quantity",
        "sales",
        "demand",
        "الكميه",
        "الكميات",
        "المبيعات",
        "البيع",
        "الطلب",
        "مبيعات",
    ],
}
_UP = [
    "increase",
    "raise",
    "up",
    "higher",
    "more",
    "grow",
    "زود",
    "زودت",
    "رفع",
    "رفعت",
    "زياده",
    "زاد",
    "زادت",
    "غليت",
    "يزيد",
    "تزيد",
    "اعلي",
]
_DOWN = [
    "decrease",
    "lower",
    "reduce",
    "cut",
    "drop",
    "fall",
    "down",
    "less",
    "discount",
    "قلل",
    "قللت",
    "نزل",
    "نزلت",
    "خفض",
    "خفضت",
    "تخفيض",
    "خصم",
    "قل",
    "قلت",
    "يقل",
    "تقل",
    "اقل",
]


def _has(clause: str, words: list[str]) -> bool:
    # Arabic conjunctions/prepositions attach to the word: "والمبيعات", "بالسعر".
    return any(re.search(rf"(^|\s)(?:و|ف|ب|ل|وال|بال|لل)?{re.escape(normalise_name(w))}", clause) for w in words)


def extract_scenario(text: str) -> dict[str, float]:
    norm = normalise_name(text.translate(_DIGITS)).replace("%", " % ").replace("٪", " % ")
    norm = re.sub(r"(\d) % ", r"\1% ", norm)
    params: dict[str, float] = {}
    # Each percentage belongs to the text between the previous percentage and itself.
    previous_end = 0
    for match in _PCT.finditer(norm):
        clause = norm[previous_end : match.end()]
        previous_end = match.end()
        value = float(match.group(1))
        subject = None
        # Cost is checked first: "سعر الشراء" is a cost, not a selling price.
        for key in ("unit_cost_change_pct", "price_change_pct", "volume_change_pct"):
            if _has(clause, _SUBJECTS[key]):
                subject = key
                break
        if subject is None or subject in params:
            continue
        if _has(clause, _DOWN):
            value = -value
        elif not _has(clause, _UP):
            continue  # direction not stated: do not guess
        params[subject] = value
    return params
