"""Generates SYNTHETIC demo sales data for a fictional Cairo grocery shop.

The output is invented for demonstrations and tests. It is not real business
data and must not be presented as such.

    python demo/generate_demo_sales.py  →  demo/demo_sales_synthetic.csv
"""

import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np

OUT = Path(__file__).with_name("demo_sales_synthetic.csv")

PRODUCTS = [
    # name, category, price, unit cost, base daily units
    ("أرز مصري 1 كجم", "بقالة", 38, 31, 22),
    ("سكر 1 كجم", "بقالة", 36, 30, 25),
    ("زيت عباد الشمس 1 لتر", "بقالة", 85, 72, 14),
    ("مكرونة 400 جم", "بقالة", 14, 10, 30),
    ("عدس أصفر 1 كجم", "بقالة", 62, 50, 6),
    ("فول مدمس علبة", "معلبات", 18, 13, 18),
    ("تونة علبة", "معلبات", 55, 44, 9),
    ("صلصة طماطم", "معلبات", 15, 11, 12),
    ("شاي 250 جم", "مشروبات", 70, 56, 10),
    ("بن تركي 200 جم", "مشروبات", 120, 95, 4),
    ("مياه معدنية 1.5 لتر", "مشروبات", 9, 6, 40),
    ("عصير برتقال 1 لتر", "مشروبات", 45, 36, 7),
    ("لبن 1 لتر", "ألبان", 40, 34, 26),
    ("جبنة بيضاء 500 جم", "ألبان", 65, 52, 11),
    ("زبادي", "ألبان", 12, 9, 20),
    ("بيض (طبق)", "ألبان", 150, 132, 8),
    ("مسحوق غسيل 1 كجم", "منظفات", 95, 76, 5),
    ("صابون سائل", "منظفات", 48, 37, 6),
    ("مناديل ورقية", "منظفات", 30, 24, 9),
    ("بسكويت", "سناكس", 10, 7, 28),
    ("شيبسي", "سناكس", 8, 6, 35),
    ("شوكولاتة", "سناكس", 25, 20, 10),
    # Priced below cost by mistake — gives the analysis a real finding to surface
    ("عسل نحل 500 جم", "بقالة", 140, 150, 2),
    ("مربى فراولة", "بقالة", 42, 45, 3),
    # Slow movers
    ("زيت زيتون 500 مل", "بقالة", 260, 215, 0.3),
    ("قهوة سريعة التحضير فاخرة", "مشروبات", 310, 250, 0.15),
]


def main() -> None:
    rng = np.random.default_rng(42)
    start, days = date(2025, 6, 1), 548  # ~18 months
    stock = {p[0]: int(p[4] * 30) + 20 for p in PRODUCTS}
    rows = []
    invoice = 10000
    for d in range(days):
        day = start + timedelta(days=d)
        season = 1 + 0.15 * np.sin(2 * np.pi * d / 365)
        trend = 1 + 0.25 * d / days
        weekend = 1.3 if day.weekday() in (3, 4) else 1.0  # Thursday/Friday peaks
        for name, cat, price, cost, base in PRODUCTS:
            lam = base * season * trend * weekend
            if name.startswith("قهوة سريعة") and d > days - 60:
                lam = 0  # stopped selling in the last two months
            units = int(rng.poisson(lam))
            if units == 0:
                continue
            invoice += 1
            stock[name] -= units
            if stock[name] < base * 5:
                stock[name] += int(base * 30) + 10  # restock
            price_now = round(price * (1 + 0.1 * (d > 365)), 2)  # price rise after a year
            rows.append(
                [
                    day.strftime("%d/%m/%Y"),
                    f"INV-{invoice}",
                    name,
                    cat,
                    units,
                    price_now,
                    round(cost * (1 + 0.1 * (d > 365)), 2),
                    round(units * price_now, 2),
                    stock[name],
                ]
            )
    # A few realistic data-quality problems
    rows[5][7] = ""  # missing total
    rows[11][4] = "٣"  # Arabic-Indic digit
    rows[20][0] = "31/02/2025"  # impossible date
    rows.append(list(rows[30]))  # exact duplicate row
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["التاريخ", "رقم الفاتورة", "المنتج", "الفئة", "الكمية", "سعر الوحدة", "تكلفة الوحدة", "الإجمالي", "المخزون"]
        )
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
