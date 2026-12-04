"""Suggests which uploaded column plays each analytical role.

A suggestion is only applied automatically when it is unambiguous (exact
synonym match on a column of a compatible type, no competing candidate).
Otherwise the dataset is marked `needs_mapping` and the owner confirms the
mapping in the UI before any analysis runs.
"""

import re
from dataclasses import dataclass
from typing import Any

ROLES: dict[str, dict[str, Any]] = {
    "date": {
        "types": {"date"},
        "synonyms": [
            "date",
            "order date",
            "invoice date",
            "sale date",
            "transaction date",
            "day",
            "تاريخ",
            "التاريخ",
            "تاريخ البيع",
            "تاريخ الفاتورة",
            "اليوم",
        ],
    },
    "product": {
        "types": {"text", "number"},
        "synonyms": [
            "product",
            "item",
            "product name",
            "item name",
            "sku",
            "description",
            "المنتج",
            "منتج",
            "الصنف",
            "صنف",
            "اسم المنتج",
            "اسم الصنف",
            "البيان",
        ],
    },
    "category": {
        "types": {"text"},
        "synonyms": ["category", "product category", "department", "group", "الفئة", "فئة", "القسم", "التصنيف", "المجموعة"],
    },
    "quantity": {
        "types": {"number"},
        "synonyms": ["quantity", "qty", "units", "units sold", "count", "الكمية", "كمية", "العدد", "عدد"],
    },
    "unit_price": {
        "types": {"number"},
        "synonyms": ["price", "unit price", "selling price", "sale price", "السعر", "سعر", "سعر الوحدة", "سعر البيع"],
    },
    "revenue": {
        "types": {"number"},
        "synonyms": [
            "revenue",
            "sales",
            "total",
            "amount",
            "total sales",
            "net sales",
            "sales amount",
            "line total",
            "المبيعات",
            "مبيعات",
            "الإجمالي",
            "الاجمالي",
            "اجمالي",
            "إجمالي",
            "المبلغ",
            "القيمة",
            "الإيراد",
            "الايراد",
            "الإيرادات",
        ],
    },
    "unit_cost": {
        "types": {"number"},
        "synonyms": [
            "cost",
            "unit cost",
            "cost price",
            "purchase price",
            "buying price",
            "التكلفة",
            "تكلفة",
            "تكلفة الوحدة",
            "سعر الشراء",
            "سعر التكلفة",
        ],
    },
    "total_cost": {
        "types": {"number"},
        "synonyms": [
            "total cost",
            "cogs",
            "cost of goods sold",
            "cost amount",
            "إجمالي التكلفة",
            "اجمالي التكلفة",
            "التكلفة الإجمالية",
            "تكلفة البضاعة",
        ],
    },
    "customer": {
        "types": {"text", "number"},
        "synonyms": ["customer", "client", "customer name", "customer id", "العميل", "عميل", "اسم العميل", "الزبون"],
    },
    "order_id": {
        "types": {"text", "number"},
        "synonyms": [
            "order id",
            "order",
            "invoice",
            "invoice no",
            "invoice number",
            "receipt",
            "transaction id",
            "رقم الفاتورة",
            "الفاتورة",
            "رقم الطلب",
            "الطلب",
            "رقم الإيصال",
        ],
    },
    "stock_on_hand": {
        "types": {"number"},
        "synonyms": [
            "stock",
            "stock on hand",
            "inventory",
            "on hand",
            "qty on hand",
            "المخزون",
            "مخزون",
            "الرصيد",
            "الكمية المتاحة",
            "المتاح",
        ],
    },
}

ROLE_KEYS = list(ROLES)


def normalise_name(name: str) -> str:
    text = name.strip().lower()
    text = re.sub("[إأآا]", "ا", text)
    text = text.replace("ة", "ه").replace("ى", "ي")
    text = re.sub(r"[ً-ْـ]", "", text)  # diacritics and tatweel
    text = re.sub(r"[_\-./()]+", " ", text)
    return " ".join(text.split())


_NORMALISED = {role: [normalise_name(s) for s in spec["synonyms"]] for role, spec in ROLES.items()}


@dataclass
class Candidate:
    column: str
    score: float


def _score(role: str, column: str) -> float:
    name = normalise_name(column)
    synonyms = _NORMALISED[role]
    if name in synonyms:
        return 1.0
    tokens = set(name.split())
    best = 0.0
    for syn in synonyms:
        syn_tokens = set(syn.split())
        if syn_tokens and syn_tokens <= tokens:
            best = max(best, 0.6 + 0.1 * min(len(syn_tokens), 3))
    return best


def suggest_mapping(columns: list[dict[str, Any]]) -> dict[str, Any]:
    """Returns {"mapping": {role: column}, "candidates": {...}, "ambiguous_roles": [...], "confident": bool}."""
    candidates: dict[str, list[Candidate]] = {}
    for role, spec in ROLES.items():
        found = [Candidate(c["name"], _score(role, c["name"])) for c in columns if c["inferred_type"] in spec["types"]]
        found = sorted((c for c in found if c.score >= 0.6), key=lambda c: -c.score)
        candidates[role] = found

    mapping: dict[str, str] = {}
    ambiguous: list[str] = []
    used: set[str] = set()
    # Assign the strongest matches first so one column is used for one role.
    order = sorted(ROLES, key=lambda r: -(candidates[r][0].score if candidates[r] else 0))
    for role in order:
        options = [c for c in candidates[role] if c.column not in used]
        if not options:
            continue
        top = options[0]
        tied = len(options) > 1 and options[1].score >= top.score - 0.05
        if top.score < 1.0 or tied:
            ambiguous.append(role)
        mapping[role] = top.column
        used.add(top.column)

    # "cost" alone is ambiguous between unit and total cost.
    bare_cost = "unit_cost" in mapping and normalise_name(mapping["unit_cost"]) in ("cost", "التكلفه", "تكلفه")
    if bare_cost and "total_cost" not in mapping and "unit_cost" not in ambiguous:
        ambiguous.append("unit_cost")

    missing = missing_requirements(mapping)
    return {
        "mapping": mapping,
        "candidates": {
            r: [{"column": c.column, "score": round(c.score, 2)} for c in cs[:3]] for r, cs in candidates.items() if cs
        },
        "ambiguous_roles": sorted(ambiguous),
        "missing_requirements": missing,
        "confident": not ambiguous and not missing,
    }


def missing_requirements(mapping: dict[str, str]) -> list[str]:
    """Minimum roles needed for sales analysis."""
    missing = []
    if "date" not in mapping:
        missing.append("date")
    if "revenue" not in mapping and not {"quantity", "unit_price"} <= set(mapping):
        missing.append("revenue_or_quantity_and_unit_price")
    return missing


def validate_mapping(mapping: dict[str, str], columns: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Validates a user-supplied mapping. Returns a list of problems (empty if valid)."""
    by_name = {c["name"]: c for c in columns}
    problems = []
    seen: dict[str, str] = {}
    for role, column in mapping.items():
        if role not in ROLES:
            problems.append({"role": role, "code": "unknown_role"})
            continue
        if column not in by_name:
            problems.append({"role": role, "code": "unknown_column"})
            continue
        if by_name[column]["inferred_type"] not in ROLES[role]["types"]:
            problems.append({"role": role, "code": "incompatible_type", "column_type": by_name[column]["inferred_type"]})
        if column in seen:
            problems.append({"role": role, "code": "column_used_twice", "other_role": seen[column]})
        seen[column] = role
    for requirement in missing_requirements(mapping):
        problems.append({"role": requirement, "code": "required"})
    return problems
