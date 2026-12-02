"""Chapter 9 lab: Listings 9.19, 9.20, 9.23.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch09_domain_model_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 9.19 ----
import datetime

from tinykit.data import make_company
from tinykit.model import Company, Money

raw = make_company()
company = Company.from_raw(raw)
print(len(company.customers), "customers,", len(company.invoices), "invoices")
print(company.invoices[-1])

for year in range(2020, 2026):
    print(year, f"{company.revenue(year)!s:>14}")
print("total", f"{company.revenue()!s:>13}")

for day in [datetime.date(2022, 1, 1), datetime.date(2025, 12, 31)]:
    active = company.active_on(day)
    billed = sum([s.monthly for s in active])
    mean = Money(round(billed.cents / len(active)))
    print(f"{day}: {len(active):,} active, billed {billed} a month, mean {mean}")

snapshot = datetime.date(2026, 1, 1)
longest = max(company.subscriptions, key=lambda s: s.tenure_months(snapshot))
print(longest.customer_id, longest.tenure_months(snapshot), "months,",
      "active" if longest.is_active(snapshot) else f"ended {longest.end_date}")


# ---- Listing 9.20 ----
import copy
import datetime

from tinykit.data import make_company
from tinykit.model import Invoice, Subscription

raw = make_company()

# Three broken records, as a buggy export might produce them.
bad = copy.deepcopy(raw)
bad["subscriptions"][4]["end_date"] = datetime.date(2019, 1, 1)
bad["subscriptions"][9]["plan"] = "Premium"
bad["invoices"][100]["paid_date"] = datetime.date(2020, 1, 1)
problems = []
for kind, cls in [("subscriptions", Subscription), ("invoices", Invoice)]:
    for row in bad[kind]:
        try:
            cls.from_dict(row)
        except ValueError as error:
            problems.append(str(error))
print(len(problems), "bad records:")
for problem in problems:
    print("  " + problem)


# ---- Listing 9.23 ----
import timeit

from tinykit.data import make_company
from tinykit.hashmap import HashMap
from tinykit.model import Company

company = Company.from_raw(make_company())
by_id = HashMap()
for customer in company.customers:
    by_id[customer.customer_id] = customer
plain = {c.customer_id: c for c in company.customers}

print(len(by_id), by_id == plain, "C00042" in by_id, by_id.get("C99999"))
print(by_id["C00042"].name, by_id["C00042"] == plain["C00042"])
stats = by_id.stats()
print({k: stats[k] for k in ["size", "capacity", "longest"]},
      f"load {stats['load']:.3f}")
print("chains:", stats["chains"])

ids = [c.customer_id for c in company.customers]
for label, table in [("HashMap", by_id), ("dict", plain)]:
    seconds = min(timeit.repeat(lambda: [table[k] for k in ids], number=20, repeat=5))
    print(f"{label:<8} {seconds / (20 * len(ids)) * 1e9:6.0f} ns per lookup")
