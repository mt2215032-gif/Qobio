"""Generates SYNTHETIC multi-line orders with customers for a fictional Cairo grocery shop.

Used to demonstrate customer segmentation, product associations and the reorder
optimiser, which need a customer column, orders with several lines, and stock.
The output is invented. It is not real business data and must not be presented as such.

Planted patterns (so tests can check the analyses find them):
  * tea and sugar, pasta and tomato sauce, white cheese and eggs are often bought together;
  * about a quarter of regular customers stop buying at some point in the last six months;
  * two products end the year with very little stock.

    python demo/generate_demo_orders.py  →  demo/demo_orders_synthetic.csv
"""

import csv
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_demo_sales import PRODUCTS  # noqa: E402

OUT = Path(__file__).with_name("demo_orders_synthetic.csv")
START, DAYS = date(2025, 6, 1), 365
N_CUSTOMERS = 450
COMPANIONS = {  # product → (companion, probability it is added to the same order)
    "شاي 250 جم": ("سكر 1 كجم", 0.6),
    "مكرونة 400 جم": ("صلصة طماطم", 0.55),
    "جبنة بيضاء 500 جم": ("بيض (طبق)", 0.45),
}
LOW_STOCK_AT_END = {"زيت عباد الشمس 1 لتر", "لبن 1 لتر"}


def main() -> None:
    rng = np.random.default_rng(7)
    names = [p[0] for p in PRODUCTS]
    info = {p[0]: p for p in PRODUCTS}
    weights = np.array([p[4] for p in PRODUCTS], dtype=float)
    weights /= weights.sum()

    # Each customer: mean days between visits, first and last active day.
    customers = []
    for i in range(N_CUSTOMERS):
        gap = float(rng.gamma(2.0, 6.0)) + 2  # mostly 4–30 days
        first = int(rng.integers(0, 120)) if rng.random() < 0.85 else int(rng.integers(120, 300))
        last = DAYS - 1
        if rng.random() < 0.25:
            last = int(rng.integers(DAYS - 180, DAYS - 45))  # stops buying
        customers.append((f"C{1001 + i}", gap, first, max(first, last)))

    visits: list[tuple[int, str]] = []
    for cid, gap, first, last in customers:
        day = first + int(rng.integers(0, int(gap) + 1))
        while day <= last:
            visits.append((day, cid))
            day += max(1, int(round(rng.exponential(gap))))
    visits.sort()

    total_units = {n: 0 for n in names}
    lines_by_day: list[list[tuple[str, str, str, int]]] = [[] for _ in range(DAYS)]
    order_no = 50000
    for day, cid in visits:
        order_no += 1
        size = int(rng.integers(1, 5))
        basket = set(rng.choice(names, size=size, replace=False, p=weights))
        for item in list(basket):
            if item in COMPANIONS and rng.random() < COMPANIONS[item][1]:
                basket.add(COMPANIONS[item][0])
        for item in sorted(basket):
            units = int(rng.integers(1, 4))
            total_units[item] += units
            lines_by_day[day].append((f"ORD-{order_no}", cid, item, units))

    # Stock: start with ~40 days of average demand, restock when low; two items run low at the end.
    avg_daily = {n: total_units[n] / DAYS for n in names}
    stock = {n: int(avg_daily[n] * 40) + 10 for n in names}
    rows = []
    for d, lines in enumerate(lines_by_day):
        day = START + timedelta(days=d)
        for order, cid, item, units in lines:
            _, cat, price, cost, _ = info[item]
            stock[item] = max(0, stock[item] - units)
            restock_ok = not (item in LOW_STOCK_AT_END and d > DAYS - 40)
            if restock_ok and stock[item] < avg_daily[item] * 7:
                stock[item] += int(avg_daily[item] * 35) + 5
            rows.append([day.isoformat(), order, cid, item, cat, units, price, cost, round(units * price, 2), stock[item]])

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "Date",
                "Order ID",
                "Customer ID",
                "Product",
                "Category",
                "Qty",
                "Unit Price",
                "Unit Cost",
                "Line Total",
                "Stock On Hand",
            ]
        )
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows, {order_no - 50000} orders to {OUT}")


if __name__ == "__main__":
    main()
