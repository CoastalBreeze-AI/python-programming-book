"""Searching, sorting, and edit distance, with comparison counting (Chapter 12).

Searches and sorts take an optional key function, as sorted() does, and an
optional tally: a one-element list whose item goes up by one per comparison.
"""
import itertools
import random
from collections.abc import Callable, Sequence
from typing import Any

Key = Callable[[Any], Any] | None
Tally = list[int] | None


def _identity(x: Any) -> Any:
    """Returns its argument unchanged; the default key."""
    return x


def _less(tally: Tally) -> Callable[[Any, Any], bool]:
    """Returns a function for a < b that counts its calls in tally[0]."""
    if tally is None:
        return lambda a, b: a < b

    def less(a: Any, b: Any) -> bool:
        tally[0] += 1
        return a < b

    return less


def linear_search(items: Sequence, target: Any, key: Key = None,
                  tally: Tally = None) -> int:
    """Returns the index of the first item whose key equals target, or -1. O(n)."""
    key = _identity if key is None else key
    for i, item in enumerate(items):
        if tally is not None:
            tally[0] += 1
        if key(item) == target:
            return i
    return -1


def binary_search(items: Sequence, target: Any, key: Key = None,
                  tally: Tally = None) -> int:
    """Returns the leftmost index at which target could be inserted in order.

    items must be sorted by key. Like bisect.bisect_left, the result i has
    key(x) < target for every x in items[:i] and for no x in items[i:].
    O(log n) comparisons.
    """
    key = _identity if key is None else key
    less = _less(tally)
    lo, hi = 0, len(items)
    # Invariant: keys in items[:lo] are < target; keys in
    # items[hi:] are not.
    while lo < hi:
        mid = (lo + hi) // 2
        if less(key(items[mid]), target):
            lo = mid + 1
        else:
            hi = mid
    return lo


def insertion_sort(items: Sequence, key: Key = None, tally: Tally = None) -> list:
    """Returns a new sorted list. Stable; O(n^2), but n - 1 compares if sorted."""
    key = _identity if key is None else key
    less = _less(tally)
    # compute each key once
    pairs = [(key(x), x) for x in items]
    for i in range(1, len(pairs)):
        current = pairs[i]
        j = i
        # Invariant: pairs[:i] is sorted. Strict < keeps the
        # sort stable.
        while j > 0 and less(current[0], pairs[j - 1][0]):
            pairs[j] = pairs[j - 1]
            j -= 1
        pairs[j] = current
    return [x for _, x in pairs]


def _merge(left: list, right: list, less: Callable[[Any, Any], bool]) -> list:
    """Merges two sorted lists of (key, item) pairs into one sorted list."""
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        # Take from the right only when strictly smaller, so
        # ties keep order.
        if less(right[j][0], left[i][0]):
            out.append(right[j])
            j += 1
        else:
            out.append(left[i])
            i += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def merge_sort(items: Sequence, key: Key = None, tally: Tally = None) -> list:
    """Returns a new sorted list. Stable; O(n log n) always; O(n) extra memory."""
    key = _identity if key is None else key
    less = _less(tally)

    def sort(pairs: list) -> list:
        if len(pairs) <= 1:
            return pairs
        mid = len(pairs) // 2
        return _merge(sort(pairs[:mid]), sort(pairs[mid:]), less)

    return [x for _, x in sort([(key(x), x) for x in items])]


def quicksort(items: Sequence, key: Key = None, tally: Tally = None,
              seed: int = 0) -> list:
    """Returns a new sorted list. Not stable.

    Random pivots from random.Random(seed) make the expected cost O(n log n)
    on every input; three-way partitioning makes repeated keys cheap; and
    recursing only on the smaller part keeps the stack depth O(log n).
    """
    key = _identity if key is None else key
    less = _less(tally)
    rng = random.Random(seed)
    a = [(key(x), x) for x in items]

    def sort(lo: int, hi: int) -> None:
        """Sorts a[lo:hi] in place."""
        while hi - lo > 1:
            pivot = a[rng.randrange(lo, hi)][0]
            # Dijkstra's three-way partition: a[lo:lt] < pivot,
            # a[lt:i] == pivot, a[i:gt] not yet examined,
            # a[gt:hi] > pivot.
            lt, i, gt = lo, lo, hi
            while i < gt:
                k = a[i][0]
                if less(k, pivot):
                    a[lt], a[i] = a[i], a[lt]
                    lt += 1
                    i += 1
                elif less(pivot, k):
                    gt -= 1
                    a[i], a[gt] = a[gt], a[i]
                else:
                    i += 1
            if lt - lo < hi - gt:
                sort(lo, lt)
                lo = gt
            else:
                sort(gt, hi)
                hi = lt

    sort(0, len(a))
    return [x for _, x in a]


def is_sorted(items: Sequence, key: Key = None) -> bool:
    """Returns True if no item's key is less than the key before it."""
    key = _identity if key is None else key
    return all(not key(b) < key(a) for a, b in itertools.pairwise(items))


def edit_distance(a: Sequence, b: Sequence) -> int:
    """Returns the Levenshtein distance between two strings (or sequences).

    Bottom-up dynamic programming keeping two rows of the table:
    O(len(a) * len(b)) time and O(len(b)) memory.
    """
    # distances from a[:0] to each b[:j]
    previous = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        current = [i]
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            # delete a[i-1]
            current.append(min(previous[j] + 1,
                               # insert b[j-1]
                               current[j - 1] + 1,
                               # substitute or keep
                               previous[j - 1] + cost))
        previous = current
    return previous[-1]


def edit_table(a: Sequence, b: Sequence) -> list[list[int]]:
    """Returns the full table D, where D[i][j] is the distance of a[:i] to b[:j]."""
    table = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        table[i][0] = i
    for j in range(len(b) + 1):
        table[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(table[i - 1][j] + 1, table[i][j - 1] + 1,
                              table[i - 1][j - 1] + cost)
    return table


def alignment(a: Sequence, b: Sequence) -> list[tuple[str, Any, Any]]:
    """Returns one cheapest list of edits that turns a into b.

    Each edit is ("keep", x, x), ("sub", x, y), ("del", x, ""), or
    ("ins", "", y), found by walking back through edit_table.
    """
    table = edit_table(a, b)
    i, j = len(a), len(b)
    edits = []
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            if table[i][j] == table[i - 1][j - 1] + cost:
                edits.append(("keep" if cost == 0 else "sub", a[i - 1], b[j - 1]))
                i, j = i - 1, j - 1
                continue
        if i > 0 and table[i][j] == table[i - 1][j] + 1:
            edits.append(("del", a[i - 1], ""))
            i -= 1
        else:
            edits.append(("ins", "", b[j - 1]))
            j -= 1
    edits.reverse()
    return edits


def closest(query: str, candidates: Sequence[str], k: int = 3,
            key: Callable[[str], str] = str.casefold) -> list[tuple[int, str]]:
    """Returns (distance, candidate) for the k distinct candidates nearest query.

    Both strings pass through key first. Ties are broken alphabetically.
    """
    q = key(query)
    scored = [(edit_distance(q, key(c)), c) for c in set(candidates)]
    return sorted(scored)[:k]
