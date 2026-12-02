"""A hash table with separate chaining, as a class (Chapter 9).

This is the design of Chapter 6's table functions (new_table, put, get,
delete), rebuilt as an object that owns its buckets. Code outside the class
has no reason to touch the buckets or the count, so these invariants hold
after every public method returns:

    - each key is stored once, in bucket hash_fn(key) % capacity;
    - len(self) is the number of keys stored;
    - len(self) <= MAX_LOAD * capacity.
"""
from collections.abc import Callable, Hashable
from typing import Any

# grow the table when size / capacity would exceed this
MAX_LOAD = 0.75
# a default that no caller can pass by accident
_MISSING = object()


class HashMap:
    """A mutable mapping from hashable keys to values, built from lists."""

    def __init__(self, items=None, capacity: int = 8, hash_fn: Callable = hash):
        if capacity < 1:
            raise ValueError(f"capacity must be at least 1, not {capacity}")
        self._buckets: list[list[tuple]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash = hash_fn
        if items is not None:
            pairs = items.items() if isinstance(items, (dict, HashMap)) else items
            for key, value in pairs:
                self[key] = value

    def _bucket(self, key: Hashable) -> list[tuple]:
        return self._buckets[self._hash(key) % len(self._buckets)]

    def __getitem__(self, key: Hashable):
        for k, v in self._bucket(key):
            if k == key:
                return v
        raise KeyError(key)

    def __setitem__(self, key: Hashable, value) -> None:
        bucket = self._bucket(key)
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        if (self._size + 1) / len(self._buckets) > MAX_LOAD:
            self._resize(2 * len(self._buckets))
            # the key's bucket has moved
            bucket = self._bucket(key)
        bucket.append((key, value))
        self._size += 1

    def __delitem__(self, key: Hashable) -> None:
        bucket = self._bucket(key)
        for i, (k, _) in enumerate(bucket):
            if k == key:
                # Order within a bucket doesn't matter, so move
                # the last pair
                # into the hole instead of shifting everything
                # after it.
                bucket[i] = bucket[-1]
                bucket.pop()
                self._size -= 1
                return
        raise KeyError(key)

    def _resize(self, capacity: int) -> None:
        old = self._buckets
        self._buckets = [[] for _ in range(capacity)]
        for bucket in old:
            for key, value in bucket:
                self._bucket(key).append((key, value))

    def __contains__(self, key: Hashable) -> bool:
        for k, _ in self._bucket(key):
            if k == key:
                return True
        return False

    def __len__(self) -> int:
        return self._size

    def __iter__(self):
        # Iterating over a fresh list of keys means that
        # changing the map
        # inside a loop can't confuse the loop. Chapter 11
        # avoids the copy.
        return iter(self.keys())

    def items(self) -> list[tuple]:
        """Every (key, value) pair, in bucket order (not insertion order)."""
        return [pair for bucket in self._buckets for pair in bucket]

    def keys(self) -> list:
        """The keys, in the same order as items()."""
        return [key for key, _ in self.items()]

    def values(self) -> list:
        """The values, in the same order as items()."""
        return [value for _, value in self.items()]

    def get(self, key: Hashable, default: Any = None):
        """Returns the value stored under key, or default if there is none."""
        try:
            return self[key]
        except KeyError:
            return default

    def pop(self, key: Hashable, default: Any = _MISSING):
        """Removes key and returns its value; returns default or raises KeyError."""
        try:
            value = self[key]
        except KeyError:
            if default is _MISSING:
                raise
            return default
        del self[key]
        return value

    def __eq__(self, other):
        # Equal to a HashMap or dict with the same pairs, in any
        # order.
        if not isinstance(other, (HashMap, dict)):
            return NotImplemented
        if len(self) != len(other):
            return False
        for key, value in self.items():
            if key not in other or other[key] != value:
                return False
        return True

    # A container that can change must not be hashable: its hash
    # would change.
    __hash__ = None

    def __repr__(self):
        pairs = ", ".join([f"{key!r}: {value!r}" for key, value in self.items()])
        return f"HashMap({{{pairs}}})"

    @property
    def capacity(self) -> int:
        """The number of buckets."""
        return len(self._buckets)

    @property
    def load_factor(self) -> float:
        """Keys per bucket. Resizing keeps it at or below MAX_LOAD."""
        return self._size / len(self._buckets)

    def stats(self) -> dict:
        """Size, capacity, load, empty buckets, longest chain, and chain counts.

        "chains" maps a chain length to the number of buckets of that length,
        as table_stats does in Chapter 6.
        """
        lengths = [len(bucket) for bucket in self._buckets]
        chains: dict[int, int] = {}
        for n in lengths:
            chains[n] = chains.get(n, 0) + 1
        return {"size": self._size, "capacity": len(lengths),
                "load": self.load_factor, "empty": chains.get(0, 0),
                "longest": max(lengths), "chains": dict(sorted(chains.items()))}
