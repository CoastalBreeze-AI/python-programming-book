"""Chapter 12 demonstrations: Listings 12.2, 12.3, 12.4, 12.5, 12.8, 12.9,
12.10, 12.11, 12.13, 12.14, 12.22, 12.23.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch12_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 12.2 ----
def flatten(items):
    """Returns the non-list values in a nested list, left to right."""
    result = []
    for item in items:
        if isinstance(item, list):
            # a smaller instance of the problem
            result.extend(flatten(item))
        else:
            result.append(item)
    return result


def leaf_paths(value, path=()):
    """Returns (path, value) for every leaf of nested dicts and lists."""
    if isinstance(value, dict):
        pairs = []
        for k, v in value.items():
            pairs.extend(leaf_paths(v, path + (k,)))
        return pairs
    if isinstance(value, list):
        pairs = []
        for i, v in enumerate(value):
            pairs.extend(leaf_paths(v, path + (i,)))
        return pairs
    # base case: not a container
    return [(path, value)]


print(flatten([1, [2, [3, 4], []], [[[5]]], 6]))
ticket = {"id": "T00042", "customer": {"id": "C00007", "plan": "basic"},
          "events": [{"kind": "opened", "by": "C00007"},
                     {"kind": "reply", "by": "agent", "tags": ["billing", "E404"]}]}
for path, leaf in leaf_paths(ticket):
    print(path, "->", leaf)


# ---- Listing 12.3 ----
import sys


def depth(n):
    """Recurses n levels deep and returns n."""
    return 0 if n == 0 else 1 + depth(n - 1)


def depth_loop(n):
    """The same computation as a loop: no stack frames pile up."""
    total = 0
    while n > 0:
        total += 1
        n -= 1
    return total


print("limit:", sys.getrecursionlimit())
print("depth(900) =", depth(900))
try:
    depth(5000)
except RecursionError as error:
    print("depth(5000) failed:", type(error).__name__, "-", error)
print("depth_loop(5000) =", depth_loop(5000))
sys.setrecursionlimit(10_000)
print("after raising the limit, depth(5000) =", depth(5000))


# ---- Listing 12.4 ----
import math


def single(n):
    """One loop: n steps."""
    steps = 0
    for i in range(n):
        steps += 1
    return steps


def nested(n):
    """A loop inside a loop: n * n steps."""
    steps = 0
    for i in range(n):
        for j in range(n):
            steps += 1
    return steps


def triangle(n):
    """The inner loop runs i times: 0 + 1 + ... + (n - 1) steps."""
    steps = 0
    for i in range(n):
        for j in range(i):
            steps += 1
    return steps


def halving(n):
    """Halve n until it reaches 1: about log2(n) steps."""
    steps = 0
    while n > 1:
        n //= 2
        steps += 1
    return steps


print(f"{'n':>6} {'single':>7} {'nested':>9} {'triangle':>9} {'n(n-1)/2':>9}"
      f" {'halving':>8} {'log2 n':>7}")
for n in [10, 100, 1000]:
    print(f"{n:>6} {single(n):>7} {nested(n):>9} {triangle(n):>9}"
          f" {n * (n - 1) // 2:>9} {halving(n):>8} {math.log2(n):>7.2f}")


# ---- Listing 12.5 ----
import bisect
import random


def binary_search(items, target):
    """Returns the leftmost index where target could be inserted in sorted items."""
    lo, hi = 0, len(items)
    # Invariant: items[:lo] < target <= items[hi:]
    while lo < hi:
        mid = (lo + hi) // 2
        if items[mid] < target:
            # target is to the right of mid
            lo = mid + 1
        else:
            # target is at mid or to its left
            hi = mid
    return lo


rng = random.Random(12)
for trial in range(10_000):
    items = sorted(rng.randrange(50) for _ in range(rng.randrange(30)))
    target = rng.randrange(-5, 55)
    assert binary_search(items, target) == bisect.bisect_left(items, target)
print("agrees with bisect_left on 10,000 random cases")
items = [10, 20, 20, 20, 30]
print([binary_search(items, t) for t in [5, 10, 20, 25, 30, 35]])


# ---- Listing 12.8 ----
import random


def insertion_sort(items):
    """Returns a sorted copy: grow a sorted prefix one item at a time."""
    a = list(items)
    for i in range(1, len(a)):
        current = a[i]
        j = i
        # Invariant: a[:i] is sorted. Shift larger items one
        # place right.
        while j > 0 and current < a[j - 1]:
            a[j] = a[j - 1]
            j -= 1
        a[j] = current
    return a


# ---- Listing 12.9 ----
def merge(left, right):
    """Merges two sorted lists into one sorted list."""
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if right[j] < left[i]:
            out.append(right[j])
            j += 1
        else:
            out.append(left[i])
            i += 1
    return out + left[i:] + right[j:]


def merge_sort(items):
    """Returns a sorted copy: sort each half, then merge the halves."""
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    return merge(merge_sort(items[:mid]), merge_sort(items[mid:]))


# ---- Listing 12.10 ----
def quicksort(items, rng):
    """Returns a sorted copy: partition around a random pivot, then recurse."""
    if len(items) <= 1:
        return list(items)
    pivot = rng.choice(items)
    smaller = [x for x in items if x < pivot]
    equal = [x for x in items if x == pivot]
    larger = [x for x in items if x > pivot]
    return quicksort(smaller, rng) + equal + quicksort(larger, rng)


data = [38, 27, 43, 3, 9, 82, 10, 27]
rng = random.Random(0)
for sort in [insertion_sort, merge_sort]:
    print(f"{sort.__name__:<15}", sort(data))
print(f"{'quicksort':<15}", quicksort(data, rng))
print("input unchanged:", data)


# ---- Listing 12.11 ----
import math
import random


class Counted:
    """Wraps a value and counts every < comparison made between wrappers."""

    comparisons = 0

    def __init__(self, value):
        self.value = value

    def __lt__(self, other):
        Counted.comparisons += 1
        return self.value < other.value


def compares_of_sorted(values):
    """Returns how many comparisons sorted() makes on values."""
    Counted.comparisons = 0
    sorted(Counted(v) for v in values)
    return Counted.comparisons


n = 100_000
rng = random.Random(0)
shuffled = rng.sample(range(n), n)
one_swap = list(range(n))
i, j = rng.randrange(n), rng.randrange(n)
one_swap[i], one_swap[j] = one_swap[j], one_swap[i]
inputs = {
    "random": shuffled,
    "sorted": list(range(n)),
    "reversed": list(range(n, 0, -1)),
    "sorted, one swap": one_swap,
    "10 sorted runs": sorted(shuffled[:n // 10]) * 10,
    "sorted + 100 random": list(range(n - 100)) + rng.sample(range(n), 100),
}
print(f"lower bound log2(n!) = {math.lgamma(n + 1) / math.log(2):,.0f}")
for name, values in inputs.items():
    print(f"{name:<22} {compares_of_sorted(values):>9,} comparisons")


# ---- Listing 12.13 ----
from functools import lru_cache

calls = 0


def fib(n):
    """The nth Fibonacci number, straight from the definition."""
    global calls
    calls += 1
    return n if n < 2 else fib(n - 1) + fib(n - 2)


@lru_cache(maxsize=None)
def fib_memo(n):
    """The same definition, with each answer remembered after it is computed."""
    return n if n < 2 else fib_memo(n - 1) + fib_memo(n - 2)


def fib_table(n):
    """Bottom-up: fill in answers from the smallest subproblem upward."""
    a, b = 0, 1                     # fib(0), fib(1)
    for _ in range(n):
        a, b = b, a + b
    return a


for n in [10, 20, 30]:
    calls = 0
    value = fib(n)
    print(f"fib({n}) = {value:,} took {calls:,} calls")
print("memoized fib(30):", fib_memo(30), fib_memo.cache_info())
print("bottom-up fib(300) has", len(str(fib_table(300))), "digits")


# ---- Listing 12.14 ----
def edit_table(a, b):
    """Bottom-up: D[i][j] is the distance from a[:i] to b[:j]."""
    D = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        D[i][0] = i
    for j in range(len(b) + 1):
        D[0][j] = j
    # row by row, so every cell's
    for i in range(1, len(a) + 1):
        # three neighbors are already known
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + cost)
    return D


a, b = "kitten", "sitting"
D = edit_table(a, b)
print("     " + "  ".join(" " + b))
for i, row in enumerate(D):
    print(f"  {(' ' + a)[i]}  " + "  ".join(str(v) for v in row))


# ---- Listing 12.22 ----
import math
import random

from tinykit.algos import merge_sort

print(f"{'n':>6} {'ceil lg n!':>11} {'Stirling':>10} {'merge worst':>12}"
      f" {'merge random':>13}")
rng = random.Random(0)
for n in [16, 256, 4096, 65536]:
    exact = math.ceil(math.lgamma(n + 1) / math.log(2))
    stirling = (n * math.log2(n) - n * math.log2(math.e)
                + 0.5 * math.log2(2 * math.pi * n))
    # merge sort's worst case for n = 2^k
    worst = n * math.log2(n) - n + 1
    tally = [0]
    merge_sort(rng.sample(range(n), n), tally=tally)
    print(f"{n:>6} {exact:>11,} {stirling:>10,.0f} {worst:>12,.0f} {tally[0]:>13,}")


# ---- Listing 12.23 ----
import random


def quicksort_compares(items, rng):
    """Returns the comparisons of a random-pivot quicksort with distinct keys.

    Partitioning m items around a pivot compares each of the other m - 1
    items with the pivot once, so that is what each call adds.
    """
    if len(items) <= 1:
        return 0
    pivot = rng.choice(items)
    smaller = [x for x in items if x < pivot]
    larger = [x for x in items if x > pivot]
    return (len(items) - 1 + quicksort_compares(smaller, rng)
            + quicksort_compares(larger, rng))


def expected(n):
    """The exact expected count, 2 (n + 1) H(n) - 4n."""
    harmonic = sum(1 / k for k in range(1, n + 1))
    return 2 * (n + 1) * harmonic - 4 * n


rng = random.Random(12)
trials = 200
print(f"{'n':>6} {'mean of 200 runs':>17} {'formula':>10} {'min':>7} {'max':>7}")
for n in [100, 1000, 10000]:
    items = list(range(n))
    counts = [quicksort_compares(items, rng) for _ in range(trials)]
    print(f"{n:>6} {sum(counts) / trials:>17,.1f} {expected(n):>10,.1f}"
          f" {min(counts):>7,} {max(counts):>7,}")
