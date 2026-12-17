"""Chapter 6 demonstrations: Listings 6.4, 6.10, 6.12, 6.22.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch06_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 6.4 ----
from tinykit.data import make_company, raw_customer_export

company = make_company()
churned = {s["customer_id"] for s in company["subscriptions"]
           if s["end_date"] is not None}
asked_to_cancel = {t["customer_id"] for t in company["tickets"]
                   if t["category"] == "cancellation"}
print("churned:", len(churned), " asked to cancel:", len(asked_to_cancel))
print("asked and churned:", len(asked_to_cancel & churned))
print("asked but stayed: ", len(asked_to_cancel - churned))
print("churned silently: ", len(churned - asked_to_cancel))

# The raw export has a duplicated line. A set finds it;
# dict.fromkeys
# removes it while keeping the first copy of every line in
# place.
lines = raw_customer_export().splitlines()
unique = list(dict.fromkeys(lines))
print("lines:", len(lines), " distinct:", len(set(lines)), " kept:", len(unique))


# ---- Listing 6.10 ----
from collections import Counter

from tinykit.data import make_company

tickets = make_company()["tickets"]
by_category = Counter(t["category"] for t in tickets)
print(by_category.most_common())
# a missing key counts as 0
print("refunds:", by_category["refund"])

# Count words across all ticket texts, after folding case.
words = Counter()
for t in tickets:
    words.update(t["text"].casefold().split())
print(words.most_common(6))

per_customer = Counter(t["customer_id"] for t in tickets)
print("busiest:", per_customer.most_common(3))
# A Counter of the counts: how many customers opened 1, 2, 3,
# ... tickets?
spread = Counter(per_customer.values())
print("customers by tickets opened:",
      [(n, spread[n]) for n in sorted(spread)][:8])
early = Counter(t["category"] for t in tickets if t["opened"].year == 2020)
late = Counter(t["category"] for t in tickets if t["opened"].year == 2025)
print("2025 minus 2020:", late - early)


# ---- Listing 6.12 ----
from tinykit.data import make_company

company = make_company()

# Index: one record per key, for O(1) lookups by id.
customer = {c["customer_id"]: c for c in company["customers"]}
print(customer["C01234"]["name"], customer["C01234"]["region"])

# Group: a list of records per key.
invoices_of = {}
for inv in company["invoices"]:
    invoices_of.setdefault(inv["customer_id"], []).append(inv)
print("invoices for C01234:", len(invoices_of["C01234"]))

# Aggregate while grouping: total invoiced per (year, month).
revenue = {}
for inv in company["invoices"]:
    month = (inv["invoice_date"].year, inv["invoice_date"].month)
    revenue[month] = revenue.get(month, 0) + inv["amount_cents"]
print("December 2025:", revenue[(2025, 12)], "cents")

# Invert: swap keys and values. This is safe only when values
# are unique.
region_of_prefix = {c["zip"][0]: c["region"] for c in company["customers"]}
prefix_of_region = {region: prefix for prefix, region in region_of_prefix.items()}
print(dict(sorted(region_of_prefix.items())))
print(prefix_of_region)


# ---- Listing 6.22 ----
import random

P = 2**61 - 1  # a prime larger than every key


def chain_lengths(keys, m, h):
    """Return the length of each of m chains when keys are hashed by h."""
    lengths = [0] * m
    for key in keys:
        lengths[h(key) % m] += 1
    return lengths


def others_per_key(lengths, n):
    """For each stored key, how many other keys share its chain, on average."""
    return sum(L * (L - 1) for L in lengths) / n


def random_universal(rng):
    """Draw h(x) = (a*x + b) mod P from the Carter-Wegman family."""
    a, b = rng.randrange(1, P), rng.randrange(P)
    return lambda x: (a * x + b) % P


rng = random.Random(6)
m, n, trials = 1024, 768, 200
random_keys = rng.sample(range(10**12), n)
# all congruent to 0 mod m
attack_keys = [m * k for k in range(n)]

for label, keys in [("random keys", random_keys), ("attack keys", attack_keys)]:
    lengths = chain_lengths(keys, m, hash)
    print(f"{label}, hash():     longest {max(lengths):4}"
          f"   others per key {others_per_key(lengths, n):8.3f}")
    results = [chain_lengths(keys, m, random_universal(rng))
               for _ in range(trials)]
    mean = sum(others_per_key(L, n) for L in results) / trials
    worst = max(max(L) for L in results)
    print(f"{label}, universal:  longest {worst:4}   others per key {mean:8.3f}"
          f"   ({trials} random h)")
print(f"bound for a universal family: (n - 1) / m = {(n - 1) / m:.3f}")
