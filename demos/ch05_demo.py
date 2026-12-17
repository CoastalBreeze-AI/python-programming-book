"""Chapter 5 demonstrations: Listings 5.9, 5.11, 5.12, 5.13, 5.15, 5.16, 5.24.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch05_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 5.9 ----
from tinykit.data import make_company

company = make_company()
invoices = company["invoices"]
mine = [inv for inv in invoices if inv["customer_id"] == "C00016"]
amounts = [inv["amount_cents"] for inv in mine]

print("invoices:", len(mine), "total:", sum(amounts))
print("smallest:", min(amounts), "largest:", max(amounts))
print("any unpaid?", any([inv["paid_date"] is None for inv in mine]))
print("all the same amount?", all([a == amounts[0] for a in amounts]))
for i, inv in enumerate(mine[:3], start=1):
    print(i, inv["invoice_id"], inv["invoice_date"], inv["paid_date"])
paid = [inv for inv in mine if inv["paid_date"] is not None]
waits = [(inv["paid_date"] - inv["invoice_date"]).days for inv in paid]
print("last three waits, newest first:", list(reversed(waits))[:3])
for inv, wait in zip(paid, waits):
    if wait > 14:
        print("late:", inv["invoice_id"], inv["invoice_date"], wait, "days")


# ---- Listing 5.11 ----
from operator import itemgetter

from tinykit.data import make_company

company = make_company()
subs = company["subscriptions"][:12]


def show(rows, title):
    print(title)
    for s in rows:
        print(f"  {s['customer_id']}  {s['plan']:<9}{s['monthly_cents']:>6}")


# Two stable passes: the least important key first, the most
# important last.
by_cents = sorted(subs, key=itemgetter("monthly_cents"), reverse=True)
by_plan = sorted(by_cents, key=itemgetter("plan"))
show(by_plan, "plan ascending, then cents descending (two passes)")

# One pass with a tuple key; negating cents reverses that key
# only.
one_pass = sorted(subs, key=lambda s: (s["plan"], -s["monthly_cents"]))
print("same order?", one_pass == by_plan)


# ---- Listing 5.12 ----
import time

from tinykit.data import make_company

amounts = [inv["amount_cents"] for inv in make_company()["invoices"]]

for trial in range(5):
    start = time.perf_counter()
    total = 0
    for a in amounts:
        total += a
    loop = time.perf_counter() - start
    start = time.perf_counter()
    built_in = sum(amounts)
    fast = time.perf_counter() - start
    print(f"trial {trial}: loop {loop * 1e6:7.1f} us, sum() {fast * 1e6:6.1f} us")
print(len(amounts), "amounts, totals agree:", total == built_in)


# ---- Listing 5.13 ----
import timeit

for n in [1_000, 10_000, 100_000, 1_000_000]:
    setup = f"items = list(range({n}))"
    absent = timeit.repeat("-1 in items", setup=setup, number=100, repeat=5)
    first = timeit.repeat("0 in items", setup=setup, number=100, repeat=5)
    print(f"n = {n:>9,}: missing {min(absent) / 100 * 1e6:9.2f} us, "
          f"first {min(first) / 100 * 1e6:5.3f} us")


# ---- Listing 5.15 ----
import sys

empty = sys.getsizeof([])
print("empty list:", empty, "bytes; empty tuple:", sys.getsizeof(()), "bytes")
items = []
capacity = 0
for n in range(1, 81):
    items.append(n)
    # 8 bytes per reference
    slots = (sys.getsizeof(items) - empty) // 8
    if slots != capacity:
        print(f"len {n:>2}: room for {slots:>2} references")
        capacity = slots
print("tuple of 80:", sys.getsizeof(tuple(items)), "bytes; list of 80:",
      sys.getsizeof(items), "bytes")


# ---- Listing 5.16 ----
import time
from collections import deque


def fill_append(n):
    items = []
    for i in range(n):
        items.append(i)
    return items


def fill_insert_front(n):
    items = []
    for i in range(n):
        items.insert(0, i)
    return items


def fill_deque_front(n):
    items = deque()
    for i in range(n):
        items.appendleft(i)
    return items


def seconds(fn, n):
    start = time.perf_counter()
    fn(n)
    return time.perf_counter() - start


print(f"{'n':>7} {'append':>9} {'insert(0)':>10} {'appendleft':>11}")
for n in [10_000, 20_000, 40_000, 80_000]:
    times = [seconds(fn, n) for fn in
             (fill_append, fill_insert_front, fill_deque_front)]
    print(f"{n:>7} {times[0]:9.4f} {times[1]:10.4f} {times[2]:11.4f}")


# ---- Listing 5.24 ----
import math

# Each growth policy maps the capacity of a full array to a
# larger capacity.


def double(capacity):
    return max(4, 2 * capacity)


def grow_1_5(capacity):
    return max(4, math.ceil(1.5 * capacity))


def cpython(capacity):
    # CPython 3.14's rule (listobject.c) for room for capacity +
    # 1 items.
    needed = capacity + 1
    return (needed + (needed >> 3) + 6) & ~3


def add_16(capacity):
    return capacity + 16


def simulate(grow, n):
    """Append n items to an empty array; return (copies, resizes, capacity).

    Resizes happen only when the array is full, so the loop jumps from one
    resize to the next instead of stepping through every append.
    """
    capacity = copies = resizes = 0
    while capacity < n:
        # every existing reference moves
        copies += capacity
        capacity = grow(capacity)
        resizes += 1
    return copies, resizes, capacity


print(f"{'policy':<8} {'n':>9} {'copies/n':>9} {'bound':>6} {'resizes':>8} "
      f"{'unused':>7}")
for name, grow, r in [("double", double, 2.0), ("x1.5", grow_1_5, 1.5),
                      ("cpython", cpython, 1.125), ("+16", add_16, None)]:
    for n in [100_000, 1_000_000]:
        copies, resizes, capacity = simulate(grow, n)
        bound = f"{r / (r - 1):6.2f}" if r else "     -"
        print(f"{name:<8} {n:>9,} {copies / n:9.3f} {bound} {resizes:8,} "
              f"{(capacity - n) / capacity:7.1%}")
