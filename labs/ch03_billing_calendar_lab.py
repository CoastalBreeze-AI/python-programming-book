"""Chapter 3 lab: Listings 3.18, 3.19, 3.20, 3.21.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch03_billing_calendar_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 3.18 ----
from tinykit.billing import add_months, billing_dates
from tinykit.data import END, make_company

company = make_company()

# The company's invoice dates, grouped by customer, in date
# order.
actual = {}
for invoice in company["invoices"]:
    customer_id = invoice["customer_id"]
    if customer_id not in actual:
        actual[customer_id] = []
    actual[customer_id].append(invoice["invoice_date"])

matched = 0
regenerated = 0
naive_count = 0
for sub in company["subscriptions"]:
    customer_id = sub["customer_id"]
    signup = sub["start_date"]
    end = sub["end_date"]
    expected = billing_dates(signup, END, end)
    regenerated += len(expected)
    if expected == actual.get(customer_id, []):
        matched += 1

    # The naive rule: bill while the bill's own date is before
    # the end date.
    anchor = signup.replace(day=min(signup.day, 28))
    naive = []
    k = 1
    day = add_months(anchor, k)
    while day <= END and (end is None or day < end):
        naive.append(day)
        k += 1
        day = add_months(anchor, k)
    naive_count += len(naive)
    if naive != expected:
        print(f"naive rule differs: {customer_id} signup {signup} end {end} "
              f"extra bill {naive[-1]}")

print(f"customers whose dates match exactly: {matched:,} of "
      f"{len(company['subscriptions']):,}")
print(f"invoices: company {len(company['invoices']):,}, regenerated "
      f"{regenerated:,}, naive rule {naive_count:,}")
print(f"customers never billed: {len(company['subscriptions']) - len(actual)}")


# ---- Listing 3.19 ----
from tinykit.billing import days_late, payment_status
from tinykit.data import SNAPSHOT, make_company

invoices = make_company()["invoices"]
counts = {"paid on time": 0, "paid late": 0, "overdue": 0, "open": 0}
worst = 0
for invoice in invoices:
    status = payment_status(invoice["invoice_date"], invoice["paid_date"],
                            SNAPSHOT)
    counts[status] += 1
    late = days_late(invoice["invoice_date"], invoice["paid_date"], SNAPSHOT)
    if late > worst:
        worst = late
        worst_invoice = invoice

for status in counts:
    share = 100 * counts[status] / len(invoices)
    print(f"{status:<13}{counts[status]:>7,}{share:>7.2f}%")
print("most days late:", worst, "on", worst_invoice["invoice_id"],
      "dated", worst_invoice["invoice_date"], "paid", worst_invoice["paid_date"])


# ---- Listing 3.20 ----
from tinykit.billing import add_months, billing_dates, prorate
from tinykit.data import END, make_company

company = make_company()

# If the company refunded the unused days of a cancelled
# customer's last
# month, what would it have paid back?
churned = 0
refunds = 0
largest = 0
for sub in company["subscriptions"]:
    end = sub["end_date"]
    if end is None:
        continue
    churned += 1
    k = len(billing_dates(sub["start_date"], END, end))
    # last service month
    start = add_months(sub["start_date"], k)
    stop = add_months(sub["start_date"], k + 1)
    used = prorate(sub["monthly_cents"], start, stop, end)
    refund = sub["monthly_cents"] - used
    refunds += refund
    if refund > largest:
        largest = refund
        who = sub["customer_id"]
        period = f"{start} to {stop}, cancelled {end}"

print("cancelled customers:", churned)
print("total refunds, cents:", refunds)
print("average refund, cents:", refunds // churned)
print(f"largest refund: {largest} cents to {who} ({period})")


# ---- Listing 3.21 ----
import datetime
import random

from tinykit.billing import add_months, days_in_month

# a fixed seed makes every run check the same cases
rng = random.Random(2026)
first = datetime.date(1900, 1, 1).toordinal()
last = datetime.date(2100, 12, 31).toordinal()
checked = 0
for _ in range(100_000):
    day = datetime.date.fromordinal(rng.randint(first, last))
    n = rng.randint(-60, 60)
    result = add_months(day, n)
    # Postcondition 1: the result is exactly n calendar months
    # away.
    months_apart = (result.year - day.year) * 12 + (result.month - day.month)
    assert months_apart == n, (day, n, result)
    # Postcondition 2: keep the day number, unless the month is
    # too short.
    assert result.day == min(day.day, days_in_month(result.year, result.month))
    # days_in_month agrees with datetime: the day after the last
    # is the 1st.
    last_day = result.replace(day=days_in_month(result.year, result.month))
    assert (last_day + datetime.timedelta(days=1)).day == 1
    checked += 1
print("checked", checked, "random cases")
