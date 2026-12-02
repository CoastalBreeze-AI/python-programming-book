"""Chapter 4 lab: Listings 4.25, 4.26, 4.27.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch04_pricing_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 4.25 ----
from tinykit.pricing import (amount_off, compose, first_months_free,
                             lifetime_value, list_price, percent_off)

price = list_price("standard", addons_cents=499)
welcome = compose(first_months_free(1), percent_off(20, months=3))
loyal = compose(percent_off(20, months=3), amount_off(500))
for name, discount in [("none", None), ("welcome", welcome), ("loyal", loyal)]:
    plain = lifetime_value(price, 24, discount)
    present = lifetime_value(price, 24, discount, monthly_rate="0.01")
    print(f"{name:<8} 24-month value {plain:>6}, at 1% a month {present:>6}")


# ---- Listing 4.26 ----
from tinykit.data import make_company
from tinykit.pricing import (amount_off, compose, first_months_free,
                             no_discount, percent_off, revenue_under)


def dollars(cents: int) -> str:
    """Formats a nonnegative number of cents as dollars, such as $54.99."""
    return f"${cents // 100:,}.{cents % 100:02d}"


invoices = make_company()["invoices"]
promotions = {
    "no promotion": no_discount,
    "first billed month free": first_months_free(1),
    "20% off for 3 months": percent_off(20, months=3),
    "$5 off every month": amount_off(500),
    "free month, then 10% off": compose(first_months_free(1), percent_off(10)),
}
base = revenue_under(invoices, no_discount)
for name, policy in promotions.items():
    revenue = revenue_under(invoices, policy)
    change = 100 * (revenue - base) / base
    print(f"{name:<26} {dollars(revenue):>15} {change:6.1f}%")


# ---- Listing 4.27 ----
from tinykit.data import make_company
from tinykit.pricing import amount_off, best_offer, first_months_free, percent_off

subscriptions = make_company()["subscriptions"]
offers = {"two_free": first_months_free(2),
          "half_off_3": percent_off(50, months=3),
          "five_off": amount_off(500)}

counts = {}
for sub in subscriptions:
    choice = best_offer(sub["monthly_cents"], 12, **offers)
    key = f"{sub['plan']:<8} {sub['monthly_cents']:>4} -> {choice}"
    counts[key] = counts.get(key, 0) + 1
for key in sorted(counts):
    print(f"{key:<30} {counts[key]:>4}")
