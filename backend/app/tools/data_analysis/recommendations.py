"""Rule-based recommendations derived from computed findings.

Each recommendation carries the exact figures that triggered it
(`evidence`). Impact is only stated when it is an observed amount (e.g. the
gross loss on negative-margin products), never an invented projection.
"""

from typing import Any


def _fmt(value: float) -> str:
    return f"{value:,.0f}"


def build_recommendations(overview: dict[str, Any], currency: str) -> list[dict[str, Any]]:
    currency_ar = {"EGP": "ج.م", "SAR": "ر.س", "AED": "د.إ", "USD": "دولار", "EUR": "يورو"}.get(currency, currency)
    recs: list[dict[str, Any]] = []
    if overview.get("status") != "ok":
        return recs

    products = overview.get("products")
    if products and products["top"]:
        top = products["top"][0]
        if top["share_pct"] is not None and top["share_pct"] >= 30 and products["count"] > 1:
            recs.append(
                {
                    "code": "revenue_concentration",
                    "title_en": f"One product brings {top['share_pct']}% of revenue",
                    "title_ar": f"منتج واحد بيجيب {top['share_pct']}% من الإيرادات",
                    "body_en": f"“{top['name']}” accounts for {top['share_pct']}% of revenue. Protect its supply and price, "
                    "and consider promoting the next best sellers to reduce the risk of depending on one item.",
                    "body_ar": f"«{top['name']}» بيمثل {top['share_pct']}% من الإيرادات. حافظ على توفره وسعره، "
                    "وفكّر تروّج للمنتجات اللي بعده عشان تقلل خطر الاعتماد على صنف واحد.",
                    "evidence": {"product": top["name"], "share_pct": top["share_pct"], "revenue": top["revenue"]},
                }
            )
        if products["count"] >= 10:
            n80 = products["products_for_80pct_revenue"]
            share_of_catalog = round(100 * n80 / products["count"], 1)
            if share_of_catalog <= 30:
                recs.append(
                    {
                        "code": "focus_core_products",
                        "title_en": f"{n80} of {products['count']} products make 80% of revenue",
                        "title_ar": f"{n80} من {products['count']} منتج بيعملوا 80% من الإيرادات",
                        "body_en": "Prioritise stock availability, shelf space and supplier terms for these products; "
                        "review whether the long tail is worth the cash tied up in it.",
                        "body_ar": "خلّي الأولوية لتوفر المنتجات دي ومكانها وشروط الموردين بتاعتها، "
                        "وراجع هل باقي الأصناف تستاهل الفلوس المتجمدة فيها.",
                        "evidence": {
                            "products_for_80pct_revenue": n80,
                            "product_count": products["count"],
                            "catalog_share_pct": share_of_catalog,
                        },
                    }
                )

    comparison = overview.get("comparison", {})
    if comparison.get("status") == "ok" and comparison["change_pct"] is not None and comparison["change_pct"] <= -10:
        recs.append(
            {
                "code": "revenue_decline",
                "title_en": f"Revenue fell {abs(comparison['change_pct'])}% in {comparison['current_period']}",
                "title_ar": f"الإيرادات نزلت {abs(comparison['change_pct'])}% في {comparison['current_period']}",
                "body_en": f"Revenue went from {_fmt(comparison['previous_revenue'])} to {_fmt(comparison['current_revenue'])} "
                f"{currency}. Check whether the drop comes from fewer transactions or smaller baskets, and from which "
                "products, before changing prices.",
                "body_ar": f"الإيرادات نزلت من {_fmt(comparison['previous_revenue'])} لـ {_fmt(comparison['current_revenue'])} "
                f"{currency_ar}. اعرف الأول النزول جاي من قلة عدد العمليات ولا صغر قيمة الفاتورة، ومن أنهي منتجات، "
                "قبل ما تغيّر الأسعار.",
                "evidence": {
                    k: comparison[k]
                    for k in ("previous_period", "current_period", "previous_revenue", "current_revenue", "change_pct")
                },
            }
        )

    profit = overview.get("profitability", {})
    if profit.get("status") in ("ok", "partial") and profit.get("negative_margin_products"):
        losers = profit["negative_margin_products"]
        loss = round(-sum(p["gross_profit"] for p in losers), 2)
        names = "، ".join(p["name"] for p in losers[:3])
        recs.append(
            {
                "code": "negative_margin_products",
                "title_en": f"{len(losers)} product(s) sold below cost",
                "title_ar": f"{len(losers)} منتج بيتباع بأقل من تكلفته",
                "body_en": f"These products lost {_fmt(loss)} {currency} in gross profit over the period "
                f"({', '.join(p['name'] for p in losers[:3])}). Check the recorded costs first; if they are right, "
                "review the selling price or supplier price.",
                "body_ar": f"المنتجات دي خسّرت {_fmt(loss)} {currency_ar} من مجمل الربح خلال الفترة ({names}). "
                "راجع التكلفة المسجلة الأول؛ لو صح، راجع سعر البيع أو سعر المورد.",
                "evidence": {"products": losers[:5], "observed_gross_loss": loss},
            }
        )
    elif profit.get("status") == "unavailable" and profit.get("reason") in ("no_cost_column", "unit_cost_without_quantity"):
        recs.append(
            {
                "code": "add_cost_data",
                "title_en": "Add cost data to see your real margins",
                "title_ar": "ضيف بيانات التكلفة عشان تشوف هامش ربحك الحقيقي",
                "body_en": "Your file has sales but no usable cost information, so profit cannot be calculated. Add a unit cost "
                "(with quantity) or total cost column and upload again.",
                "body_ar": "الملف فيه مبيعات بس مفيهوش تكلفة نقدر نستخدمها، فمش ممكن نحسب الربح. ضيف عمود تكلفة الوحدة "
                "(مع الكمية) أو إجمالي التكلفة وارفع الملف تاني.",
                "evidence": {"reason": profit.get("reason")},
            }
        )

    inventory = overview.get("inventory", {})
    if inventory.get("status") == "ok":
        slow = inventory.get("slow_movers") or []
        if slow:
            recs.append(
                {
                    "code": "slow_movers",
                    "title_en": f"{len(slow)} slow-moving product(s)",
                    "title_ar": f"{len(slow)} منتج حركته بطيئة",
                    "body_en": "These products sell rarely or stopped selling. Consider bundles, a limited discount, or not "
                    "re-ordering them, to free cash and space.",
                    "body_ar": "المنتجات دي بتتباع نادرًا أو وقفت. فكّر في عروض مجمّعة أو خصم محدود أو إنك متطلبهاش تاني، "
                    "عشان توفّر فلوس ومكان.",
                    "evidence": {"products": slow[:5]},
                }
            )
        risks = (inventory.get("stock") or {}).get("stockout_risk") or []
        if risks:
            recs.append(
                {
                    "code": "stockout_risk",
                    "title_en": f"{len(risks)} product(s) may run out within 14 days",
                    "title_ar": f"{len(risks)} منتج ممكن يخلص خلال 14 يوم",
                    "body_en": "Based on the last 28 days of sales, current stock covers less than two weeks. Re-order the "
                    "fast sellers first.",
                    "body_ar": "على حسب مبيعات آخر 28 يوم، المخزون الحالي يكفي أقل من أسبوعين. اطلب الأصناف السريعة الأول.",
                    "evidence": {"products": risks[:5]},
                }
            )
    return recs


def build_customer_recommendations(result: dict[str, Any], currency: str) -> list[dict[str, Any]]:
    """Only proposed when the overdue rule did better than the base rate on past data."""
    if result.get("status") != "ok":
        return []
    lapsing = result["lapsing"]
    ev = lapsing["evaluation"]
    share = lapsing["overdue_revenue_share_pct"] or 0
    validated = (
        ev.get("status") == "ok"
        and ev["precision_pct"] is not None
        and ev["base_rate_pct"] is not None
        and ev["precision_pct"] > ev["base_rate_pct"]
    )
    if lapsing["overdue_customers"] == 0 or share < 5 or not validated:
        return []
    n = lapsing["overdue_customers"]
    return [
        {
            "code": "contact_overdue_customers",
            "title_en": f"{n} regular customers are overdue ({share}% of revenue)",
            "title_ar": f"{n} عميل منتظم متأخرين عن عادتهم ({share}% من الإيرادات)",
            "body_en": "These customers have gone more than twice their usual gap without buying. On your past data "
            f"this rule was right {ev['precision_pct']}% of the time, against {ev['base_rate_pct']}% for a random "
            "customer. Consider a personal check-in with the highest-spending ones before offering any discount.",
            "body_ar": "العملاء دول عدّوا أكتر من ضعف المدة اللي بيشتروا فيها عادةً من غير ما يشتروا. على بياناتك القديمة "
            f"القاعدة دي صدقت {ev['precision_pct']}% من المرات، مقابل {ev['base_rate_pct']}% لأي عميل عشوائي. "
            "ممكن تبتدي بتواصل شخصي مع أعلاهم في الشراء قبل ما تفكر في أي خصم.",
            "evidence": {
                "overdue_customers": n,
                "overdue_revenue": lapsing["overdue_revenue"],
                "overdue_revenue_share_pct": share,
                "precision_pct": ev["precision_pct"],
                "base_rate_pct": ev["base_rate_pct"],
                "currency": currency,
            },
        }
    ]


def build_association_recommendations(result: dict[str, Any], currency: str) -> list[dict[str, Any]]:
    """Proposes testing the strongest pair that held up on later orders and is available."""
    if result.get("status") != "ok":
        return []
    usable = [
        r
        for r in result["rules"]
        if r["holdout_verdict"] == "held_up" and r["suggested_availability"] in ("in_stock", "sold_recently")
    ]
    if not usable:
        return []
    r = usable[0]
    a, b = r["if_bought"], r["also_bought"]
    return [
        {
            "code": "test_product_pairing",
            "title_en": f"Customers who buy “{a}” often also buy “{b}”",
            "title_ar": f"اللي بيشتري «{a}» غالبًا بيشتري «{b}» كمان",
            "body_en": f"{r['confidence_pct']}% of orders with “{a}” also had “{b}”, against {r['baseline_pct']}% of all "
            "orders, and the pattern held on later orders. Try placing them together or suggesting one with the "
            "other for a few weeks, then compare sales. A bundle discount is optional: check both margins first.",
            "body_ar": f"{r['confidence_pct']}% من الطلبات اللي فيها «{a}» كان فيها «{b}»، مقابل {r['baseline_pct']}% من كل "
            "الطلبات، والنمط ده اتكرر في الطلبات الأحدث. جرّب تحطهم جنب بعض أو تقترح واحد مع التاني كام أسبوع "
            "وقارن المبيعات. خصم الباقة اختياري: راجع هامش ربح الاتنين الأول.",
            "evidence": {
                "if_bought": a,
                "also_bought": b,
                "orders_together": r["orders_together"],
                "confidence_pct": r["confidence_pct"],
                "baseline_pct": r["baseline_pct"],
                "lift": r["lift"],
                "holdout_confidence_pct": r["holdout"]["confidence_pct"],
            },
        }
    ]
