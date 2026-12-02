"""Chapter 12 lab: Listings 12.19, 12.20, 12.21.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch12_sorting_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 12.19 ----
import math
import random

from tinykit.algos import insertion_sort, is_sorted, merge_sort, quicksort

SIZES = [1000, 2000, 4000, 8000, 16000]
rng = random.Random(12)
inputs = {}
for n in SIZES:
    inputs[n] = {"random": rng.sample(range(n), n), "sorted": list(range(n)),
                 "reversed": list(range(n, 0, -1))}


def count(sort, values):
    """Returns the comparisons sort makes on values, checking the result."""
    tally = [0]
    result = sort(values, tally=tally)
    assert is_sorted(result) and len(result) == len(values)
    return tally[0]


print(f"{'algorithm':<14} {'input':<9}" + "".join(f"{n:>12,}" for n in SIZES))
for sort in [insertion_sort, merge_sort, quicksort]:
    for kind in ["random", "sorted", "reversed"]:
        cells = []
        for n in SIZES:
            # Insertion sort on large unsorted inputs takes too
            # long to wait for.
            if sort is insertion_sort and kind != "sorted" and n > 4000:
                cells.append(f"{'-':>12}")
            else:
                cells.append(f"{count(sort, inputs[n][kind]):>12,}")
        print(f"{sort.__name__:<14} {kind:<9}" + "".join(cells))
print(f"{'n log2 n':<24}" + "".join(f"{round(n * math.log2(n)):>12,}" for n in SIZES))
print(f"{'n^2 / 4':<24}" + "".join(f"{n * n // 4:>12,}" for n in SIZES))


# ---- Listing 12.20 ----
import random
import time

from tinykit.algos import merge_sort, quicksort


def seconds(sort, values, repeat=5):
    """Returns the best of several timings of sort(values), in seconds."""
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        sort(values)
        best = min(best, time.perf_counter() - start)
    return best


n = 16_000
values = random.Random(1).sample(range(n), n)
times = {name: seconds(sort, values) for name, sort in
         [("sorted", sorted), ("merge_sort", merge_sort), ("quicksort", quicksort)]}
for name, t in times.items():
    print(f"{name:<15} n={n:,}  {t * 1000:8.2f} ms  "
          f"({t / times['sorted']:5.1f} x sorted)")


# ---- Listing 12.21 ----
import unicodedata

from tinykit.algos import closest
from tinykit.data import make_company


def fold(name):
    """Case- and accent-insensitive form of a name (a local copy of Chapter 7's)."""
    decomposed = unicodedata.normalize("NFKD", name.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


names = sorted({c["name"] for c in make_company()["customers"]})
print(f"{len(names):,} distinct customer names")
queries = ["Omar Chne", "Victor Takahahsi", "Kenji OBrien", "Wei Sorensen",
           "Rosa Kowlaski", "zoe muller", "OBRIEN"]
for query in queries:
    matches = closest(query, names, k=2, key=fold)
    print(f"{query!r:<20} -> " + ", ".join(f"{n} ({d})" for d, n in matches))
