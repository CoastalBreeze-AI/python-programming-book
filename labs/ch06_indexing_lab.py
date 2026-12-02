"""Chapter 6 lab: Listings 6.19, 6.20, 6.21.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch06_indexing_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 6.19 ----
from tinykit.data import make_company, CONTRACTS, REGIONS
from tinykit.index import count_by, group_by, join

company = make_company()
people = join(company["customers"], company["subscriptions"], "customer_id")
print(len(people), "rows; columns:", ", ".join(list(people[0])[:4]), "...",
      ", ".join(list(people[0])[-3:]))

# Churn rate by contract and region: counts, then one division
# per group.
def churn_rate(rows):
    return sum(p["end_date"] is not None for p in rows) / len(rows)

cells = group_by(people, ("contract", "region"))
by_contract = group_by(people, "contract")
print(f"{'contract':<16}" + "".join(f"{r:>8}" for r in REGIONS) + f"{'all':>8}")
for contract in CONTRACTS:
    rates = [churn_rate(cells[(contract, region)]) for region in REGIONS]
    rates.append(churn_rate(by_contract[contract]))
    print(f"{contract:<16}" + "".join(f"{rate:8.3f}" for rate in rates))

# Tickets per customer, with a left join so customers without
# tickets stay.
per_customer = count_by(company["tickets"], "customer_id")
counts = [{"customer_id": cid, "tickets": n} for cid, n in per_customer.items()]
with_counts = join(people, counts, "customer_id", how="left")
none = sum(p["tickets"] is None for p in with_counts)
print("customers with no tickets:", none, "of", len(with_counts))
for contract, rows in group_by(with_counts, "contract").items():
    total = sum(p["tickets"] or 0 for p in rows)
    print(f"{contract:<16} {total / len(rows):5.2f} tickets per customer")


# ---- Listing 6.20 ----
from tinykit.data import make_company
from tinykit.index import find_duplicates, normalize_email

customers = make_company()["customers"]


def email_key(customer):
    return normalize_email(customer["email"])


print("groups sharing an email:", len(find_duplicates(customers, email_key)))

# Plant a duplicate: customer C00009 signs up again with a
# messier address.
again = dict(customers[8], customer_id="C02001",
             email=" Ian.Patel+promo@Example.ORG")
for group in find_duplicates(customers + [again], email_key):
    print([(c["customer_id"], c["email"]) for c in group])

by_person = find_duplicates(customers, ("name", "birth_year"))
sizes = [len(group) for group in by_person]
print("groups sharing name and birth year:", len(by_person),
      " customers in them:", sum(sizes), " largest:", max(sizes))
for group in by_person[:2]:
    print([(c["customer_id"], c["name"], c["birth_year"], c["email"])
           for c in group])


# ---- Listing 6.21 ----
import math
import timeit

from tinykit.data import make_company
from tinykit.index import get, new_table, put, table_stats

ids = [c["customer_id"] for c in make_company()["customers"]]
table, builtin = new_table(), {}
for k, cid in enumerate(ids):
    put(table, cid, k)
    builtin[cid] = k
stats = table_stats(table)
print({k: stats[k] for k in ("size", "capacity", "load", "empty", "longest")})
# If hashes behave like random numbers, chain lengths follow a
# Poisson law.
for length, buckets in stats["chains"].items():
    expected = (stats["capacity"] * math.exp(-stats["load"])
                * stats["load"] ** length / math.factorial(length))
    print(f"chains of length {length}: {buckets:5}  (Poisson: {expected:7.1f})")

def per_call(fn):
    """Return the best time per call of fn over 5 runs, in nanoseconds."""
    return min(timeit.repeat(fn, number=20_000, repeat=5)) / 20_000 * 1e9

print(f"tinykit get: {per_call(lambda: get(table, 'C01234')):6.0f} ns")
print(f"dict.get:    {per_call(lambda: builtin.get('C01234')):6.0f} ns")
print(f"dict[key]:   {per_call(lambda: builtin['C01234']):6.0f} ns")
