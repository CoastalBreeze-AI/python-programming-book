"""Sequence tools for the company's revenue series (Chapter 5).

Every function takes and returns lists and tuples. Money is an int number
of cents. Chapter 6 rewrites the grouping and deduplication functions with
dictionaries and sets, which make them faster.
"""
import random
import time
from collections.abc import Callable, Sequence


def running_total(values: Sequence[int]) -> list[int]:
    """Return the list of partial sums: values[0], values[0] + values[1], ..."""
    totals = []
    total = 0
    for value in values:
        total += value
        totals.append(total)
    return totals


def moving_average(values: Sequence[float], k: int) -> list[float]:
    """Return the means of each window of k consecutive values.

    The result has len(values) - k + 1 entries. The window sum is updated
    by adding the value that enters and subtracting the one that leaves, so
    the cost is O(n), not O(n * k).
    """
    if not 1 <= k <= len(values):
        raise ValueError(f"window k={k} must be between 1 and {len(values)}")
    window = sum(values[:k])
    averages = [window / k]
    for i in range(k, len(values)):
        window += values[i] - values[i - k]
        averages.append(window / k)
    return averages


def chunks(items: Sequence, size: int) -> list[list]:
    """Split items into lists of length size; the last may be shorter."""
    if size < 1:
        raise ValueError(f"chunk size must be at least 1, not {size}")
    return [list(items[i:i + size]) for i in range(0, len(items), size)]


def dedupe(items: Sequence) -> list:
    """Return items without repeats, keeping each first occurrence in order.

    Each `in` test scans the result list, so this is O(n**2) in the worst
    case. Chapter 6 replaces the scan with a set and makes it O(n).
    """
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result


def dedupe_sorted(items: Sequence) -> list:
    """Like dedupe, in O(n log n), for items that can be compared with <.

    Sort the positions by item. Because the sort is stable, the first
    position in each run of equal items is that item's first occurrence.
    """
    order = sorted(range(len(items)), key=lambda i: items[i])
    firsts = []
    for j, i in enumerate(order):
        if j == 0 or items[i] != items[order[j - 1]]:
            firsts.append(i)
    firsts.sort()
    return [items[i] for i in firsts]


def top_k(items: Sequence, k: int, key: Callable | None = None) -> list:
    """Return the k largest items by key, largest first.

    Ties keep their input order, because sorted is stable even with
    reverse=True.
    """
    if k < 0:
        raise ValueError(f"k must not be negative, not {k}")
    return sorted(items, key=key, reverse=True)[:k]


def sum_by_key(pairs: Sequence[tuple]) -> list[tuple]:
    """Sum the amounts of (key, amount) pairs that share a key.

    Returns (key, total) tuples sorted by key. Sorting brings equal keys
    together, so one pass adds up each run: O(n log n) in all.
    """
    result = []
    for key, amount in sorted(pairs, key=lambda pair: pair[0]):
        if result and result[-1][0] == key:
            result[-1] = (key, result[-1][1] + amount)
        else:
            result.append((key, amount))
    return result


def monthly_revenue(invoices: Sequence[dict]) -> list[tuple[int, int, int]]:
    """Return (year, month, cents) tuples of invoiced revenue, in date order."""
    pairs = [((inv["invoice_date"].year, inv["invoice_date"].month),
              inv["amount_cents"]) for inv in invoices]
    return [(year, month, cents) for (year, month), cents in sum_by_key(pairs)]


def time_it(fn: Callable, *args, repeat: int = 5) -> float:
    """Call fn(*args) repeat times and return the fastest time in seconds.

    The minimum is the least disturbed by other work on the machine.
    """
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        fn(*args)
        best = min(best, time.perf_counter() - start)
    return best


def random_ints(n: int, distinct: int, seed: int = 0) -> list[int]:
    """Return n random ints from range(distinct), from a seeded generator."""
    rng = random.Random(seed)
    return [rng.randrange(distinct) for _ in range(n)]


def time_growth(fn: Callable, sizes: Sequence[int],
                make_input: Callable | None = None,
                repeat: int = 3) -> list[tuple]:
    """Time fn on inputs of each size; return (n, seconds, ratio) tuples.

    make_input(n) builds the input (by default, n random ints with about
    n // 2 distinct values). ratio is seconds divided by the previous row's
    seconds, or None in the first row: about 2 when the size doubles and the
    cost is linear, about 4 when it is quadratic.
    """
    rows = []
    for n in sizes:
        if make_input is None:
            data = random_ints(n, max(1, n // 2))
        else:
            data = make_input(n)
        seconds = time_it(fn, data, repeat=repeat)
        ratio = seconds / rows[-1][1] if rows else None
        rows.append((n, seconds, ratio))
    return rows
