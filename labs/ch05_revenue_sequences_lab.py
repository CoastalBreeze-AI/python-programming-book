"""Chapter 5 lab: Listings 5.21, 5.22, 5.23.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch05_revenue_sequences_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 5.21 ----
from tinykit.data import make_company
from tinykit.seq import chunks, monthly_revenue, moving_average, running_total

company = make_company()
months = monthly_revenue(company["invoices"])
print(len(months), "months, from", months[0][:2], "to", months[-1][:2])

# Twelve months per row; the first row is short because billing
# began in February.
for year_rows in chunks(months[:11], 11) + chunks(months[11:], 12):
    year = year_rows[0][0]
    total = sum([c for _, _, c in year_rows])
    print(f"{year}: {len(year_rows):>2} months, {total:>11,} cents")

cents = [c for _, _, c in months]
cumulative = running_total(cents)
smooth = moving_average(cents, 3)
print("month     revenue  3-month avg   cumulative")
for (year, month, c), avg, cum in zip(months[-6:], smooth[-6:], cumulative[-6:]):
    print(f"{year}-{month:02d} {c:>10,} {avg:>12,.0f} {cum:>12,}")


# ---- Listing 5.22 ----
from tinykit.data import make_company
from tinykit.seq import sum_by_key, top_k

company = make_company()
customers = company["customers"]
pairs = [(inv["customer_id"], inv["amount_cents"]) for inv in company["invoices"]]
totals = sum_by_key(pairs)
print(len(totals), "customers were invoiced at least once")

best = top_k(totals, 10, key=lambda pair: pair[1])
for rank, (customer_id, cents) in enumerate(best, start=1):
    # Ids run C00001, C00002, ... in list order, so the number
    # gives the position.
    who = customers[int(customer_id[1:]) - 1]
    assert who["customer_id"] == customer_id
    print(f"{rank:>2}. {customer_id} {who['name']:<20} {cents:>8,} "
          f"since {who['signup_date']}")


# ---- Listing 5.23 ----
from tinykit.seq import dedupe, dedupe_sorted, time_growth


def dedupe_dict(items):
    """A preview of Chapter 6: dict keys are unique and keep insertion order."""
    return list(dict.fromkeys(items))


sizes = [2_000, 4_000, 8_000, 16_000, 32_000]
results = [time_growth(fn, sizes) for fn in (dedupe, dedupe_sorted, dedupe_dict)]
print(f"{'n':>6} | {'dedupe':>15} | {'dedupe_sorted':>15} | {'dict.fromkeys':>15}")
for i, n in enumerate(sizes):
    cells = []
    for rows in results:
        _, seconds, ratio = rows[i]
        cells.append(f"{seconds:8.5f} " + (f"x{ratio:4.1f}" if ratio else "     "))
    print(f"{n:>6} | " + " | ".join(cells))
