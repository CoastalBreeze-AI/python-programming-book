"""Chapter 3 demonstrations: Listings 3.1, 3.2, 3.3, 3.5, 3.6, 3.8, 3.10, 3.12,
3.22.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch03_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 3.1 ----
from tinykit.data import make_company

subscriptions = make_company()["subscriptions"]
sub = subscriptions[0]
cents = sub["monthly_cents"]

if cents >= 7999:
    tier = "top"
elif cents >= 5499:
    tier = "middle"
else:
    tier = "entry"
print(sub["customer_id"], sub["plan"], cents, tier)

# A conditional expression chooses between two values.
label = "active" if sub["end_date"] is None else "cancelled"
print("status:", label)

# Nested decisions: the inner test runs only when the outer one
# is true.
if sub["contract"] == "month-to-month":
    if sub["payment_method"] == "electronic":
        print("month-to-month, pays electronically")
    else:
        print("month-to-month, pays by", sub["payment_method"])
else:
    print("on a contract:", sub["contract"])


# ---- Listing 3.2 ----
# How many monthly bills of $54.99 does it take to pass $500?
monthly = 5499
target = 50000
paid = 0
months = 0
while paid <= target:
    # progress: paid grows by a positive amount each pass
    paid += monthly
    months += 1
print(months, "bills, total", paid)

# A sentinel loop: read entries until the line "END". Blank
# lines are skipped.
lines = ["2999", "", "5499", "7999", "END", "1234"]
total = 0
i = 0
while True:
    line = lines[i]
    i += 1
    if line == "END":
        break
    if line == "":
        continue
    total += int(line)
print("total before END:", total)


# ---- Listing 3.3 ----
# A Python transcription of the Zune 30's day-to-year loop. days
# counts
# from January 1, 1980, which is day 1; 10593 is December 31,
# 2008.
days = 10593
year = 1980
steps = 0
while days > 365:
    steps += 1
    if steps > 1_000_000:
        print("gave up after", steps - 1, "passes")
        break
    leap = (year % 4 == 0 and year % 100 != 0) or year % 400 == 0
    if leap:
        if days > 366:
            days -= 366
            year += 1
    else:
        days -= 365
        year += 1
else:
    print("finished normally")
print("year", year, "day", days)


# ---- Listing 3.5 ----
from tinykit.data import make_company

company = make_company()
invoices = company["invoices"]

# Counting and accumulating: one pass over 30,060 invoices.
december = 0
revenue_2025 = 0
for invoice in invoices:
    day = invoice["invoice_date"]
    if day.year == 2025:
        revenue_2025 += invoice["amount_cents"]
        if day.month == 12:
            december += 1
print("invoices in December 2025:", december)
print("revenue in 2025, cents:", revenue_2025)

# Revenue by year, with a dict as the accumulator (Chapter 6
# says more).
by_year = {}
for invoice in invoices:
    year = invoice["invoice_date"].year
    by_year[year] = by_year.get(year, 0) + invoice["amount_cents"]
for year in range(2020, 2026):
    print(year, by_year[year])

# enumerate numbers the items; zip walks two lists side by side.
customers = company["customers"]
subscriptions = company["subscriptions"]
for i, (cust, sub) in enumerate(zip(customers, subscriptions), start=1):
    if i > 3:
        break
    print(i, cust["name"], sub["plan"], sub["monthly_cents"])


# ---- Listing 3.6 ----
from tinykit.data import make_company

tickets = make_company()["tickets"]

# Route each ticket to a queue by matching on (category,
# priority).
queues = {}
for ticket in tickets:
    match (ticket["category"], ticket["priority"]):
        case ("cancellation", _):
            queue = "retention"
        case ("billing" | "account", 4):
            queue = "urgent accounts"
        case ("technical", p) if p >= 3:
            queue = "engineering"
        case (category, _):
            queue = category + " desk"
    queues[queue] = queues.get(queue, 0) + 1

for queue in ["retention", "urgent accounts", "engineering", "technical desk",
              "billing desk", "account desk"]:
    print(f"{queue:<16}{queues[queue]:>6,}")
print(f"{'total':<16}{len(tickets):>6,}")


# ---- Listing 3.8 ----
import datetime

from tinykit.data import PLAN_PRICE_CENTS, SNAPSHOT

# Requests typed by a support agent: a plan and a start date for
# each.
requests = [("standard", "2025-03-14"), ("gold", "2025-04-01"),
            ("basic", "2025-02-30"), ("premium", "2026-07-04"),
            ("basic", "March 3")]

accepted = 0
for plan, text in requests:
    try:
        price = PLAN_PRICE_CENTS[plan]
        start = datetime.date.fromisoformat(text)
        if start > SNAPSHOT:
            raise ValueError(f"start date {start} is after {SNAPSHOT}")
    except KeyError:
        print(f"rejected {plan!r}: no such plan")
    except ValueError as error:
        print(f"rejected {text!r}: {error}")
    else:
        accepted += 1
        print(f"accepted {plan} from {start} at {price} cents a month")
print(accepted, "of", len(requests), "accepted")


# ---- Listing 3.10 ----
# Divide x by y by repeated subtraction, checking the invariant
# as we go.
x = 47
y = 5
assert x >= 0 and y > 0, "precondition: x >= 0 and y > 0"
q = 0
r = x
while r >= y:
    assert x == q * y + r and r >= 0, "invariant"
    old_r = r
    q += 1
    r -= y
    assert r < old_r, "variant: r must decrease"
assert x == q * y + r and 0 <= r < y, "postcondition"
print(f"{x} = {q} * {y} + {r}")


# ---- Listing 3.12 ----
import datetime

# Day 1 is January 1, 1980, as on the Zune.
origin = datetime.date(1980, 1, 1).toordinal()

errors = 0
# through December 31, 2030
for days_since in range(1, 18_629):
    days = days_since
    year = 1980
    # Invariant: days_since is days plus the lengths of years
    # 1980..year-1,
    # and days >= 1. Variant: days, which falls by 365 or 366
    # each pass.
    while True:
        leap = (year % 4 == 0 and year % 100 != 0) or year % 400 == 0
        if leap:
            length = 366
        else:
            length = 365
        if days <= length:
            break
        days -= length
        year += 1
    # Check the answer against the standard library's calendar.
    truth = datetime.date.fromordinal(origin + days_since - 1)
    day_of_year = (truth - datetime.date(truth.year, 1, 1)).days + 1
    if (year, days) != (truth.year, day_of_year):
        errors += 1
print("checked", days_since, "days;", errors, "errors")
print("last day:", truth, "is day", days, "of", year)


# ---- Listing 3.22 ----
# Check the verification conditions of the division loop on
# every state
# in a small box. I is the invariant; "weak" leaves out r >= 0.
# Each
# implication A => C is written (not A) or C.
for name in ["strong", "weak"]:
    checked = 0
    failure = None
    for x in range(0, 31):
        for y in range(1, 9):
            for q in range(0, 31):
                for r in range(-5, 31):
                    p = x >= 0 and y > 0
                    i = x == q * y + r and (name == "weak" or r >= 0)
                    i_entry = x == 0 * y + x and (name == "weak" or x >= 0)
                    i_next = (x == (q + 1) * y + (r - y)
                              and (name == "weak" or r - y >= 0))
                    b = r >= y
                    post = x == q * y + r and 0 <= r < y
                    checks = [
                        ("entry", not p or i_entry),
                        ("body", not (p and i and b) or i_next),
                        ("exit", not (p and i and not b) or post),
                        ("variant", not (p and i and b) or (r >= 0 and r - y < r)),
                    ]
                    for label, ok in checks:
                        checked += 1
                        if not ok and failure is None:
                            failure = f"{label} at x={x} y={y} q={q} r={r}"
    print(f"{name}: {checked:,} conditions checked, first failure: {failure}")
