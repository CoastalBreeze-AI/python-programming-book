"""Hash tables and dictionary patterns for the company's records (Chapter 6).

The first half builds a hash table with separate chaining out of plain
lists, as functions over a table record, since classes arrive in Chapter 9:

    table = new_table()
    put(table, "C00001", "Ana Chen")
    get(table, "C00001")              -> "Ana Chen"

The second half uses Python's dict to index, group, count, and join lists
of records, and to find likely duplicate customers. A key may be a field
name, a tuple of field names (giving a tuple key), or a function of a record.
"""
from collections import Counter
from collections.abc import Callable, Hashable

# grow the table when size / capacity would exceed this
MAX_LOAD = 0.75


def new_table(capacity: int = 8, hash_fn: Callable = hash) -> dict:
    """Return an empty hash table with `capacity` buckets.

    The table is a record with three fields: "buckets", a list of lists of
    (key, value) pairs; "size", the number of keys stored; and "hash", the
    function that turns a key into an int. Passing a different hash_fn lets
    you experiment with good and bad hash functions.
    """
    if capacity < 1:
        raise ValueError(f"capacity must be at least 1, not {capacity}")
    return {"buckets": [[] for _ in range(capacity)], "size": 0,
            "hash": hash_fn}


def _bucket(table: dict, key: Hashable) -> list:
    """Return the bucket (a list of pairs) where key belongs."""
    buckets = table["buckets"]
    return buckets[table["hash"](key) % len(buckets)]


def put(table: dict, key: Hashable, value) -> None:
    """Store value under key, replacing any value already stored there."""
    bucket = _bucket(table, key)
    for i, (k, _) in enumerate(bucket):
        if k == key:
            bucket[i] = (key, value)
            return
    if (table["size"] + 1) / len(table["buckets"]) > MAX_LOAD:
        _resize(table, 2 * len(table["buckets"]))
        # the key's bucket has moved
        bucket = _bucket(table, key)
    bucket.append((key, value))
    table["size"] += 1


def get(table: dict, key: Hashable, default=None):
    """Return the value stored under key, or default if there is none."""
    for k, v in _bucket(table, key):
        if k == key:
            return v
    return default


def contains(table: dict, key: Hashable) -> bool:
    """Return True if key is stored in the table."""
    return any([k == key for k, _ in _bucket(table, key)])


def delete(table: dict, key: Hashable) -> None:
    """Remove key and its value; raise KeyError if key isn't there."""
    bucket = _bucket(table, key)
    for i, (k, _) in enumerate(bucket):
        if k == key:
            # Order within a bucket doesn't matter, so move the
            # last pair
            # into the hole instead of shifting everything after
            # it.
            bucket[i] = bucket[-1]
            bucket.pop()
            table["size"] -= 1
            return
    raise KeyError(key)


def _resize(table: dict, capacity: int) -> None:
    """Move every pair into a new list of `capacity` buckets."""
    old = table["buckets"]
    table["buckets"] = [[] for _ in range(capacity)]
    for bucket in old:
        for key, value in bucket:
            _bucket(table, key).append((key, value))


def items(table: dict) -> list:
    """Return every (key, value) pair, in bucket order (not insertion order)."""
    return [pair for bucket in table["buckets"] for pair in bucket]


def table_stats(table: dict) -> dict:
    """Summarize how evenly the keys are spread over the buckets.

    Returns the size, capacity, load factor, number of empty buckets,
    longest chain, and "chains": a dict from chain length to the number
    of buckets with that length.
    """
    lengths = [len(bucket) for bucket in table["buckets"]]
    return {
        "size": table["size"],
        "capacity": len(lengths),
        "load": table["size"] / len(lengths),
        "empty": lengths.count(0),
        "longest": max(lengths),
        "chains": dict(sorted(Counter(lengths).items())),
    }


# Dictionary patterns over lists of records
# ---------------------------------

def key_function(key) -> Callable:
    """Turn a key spec into a function of a record.

    "region" gives record["region"]; ("plan", "contract") gives the tuple
    (record["plan"], record["contract"]); a callable is returned unchanged.
    """
    if callable(key):
        return key
    if isinstance(key, str):
        return lambda record: record[key]
    names = tuple(key)
    return lambda record: tuple([record[name] for name in names])


def index_by(records: list, key) -> dict:
    """Return a dict from each record's key to the record.

    The key must be unique: a repeated key raises ValueError, because an
    index that silently kept only the last record would lose data.
    """
    key_of = key_function(key)
    index = {}
    for record in records:
        k = key_of(record)
        if k in index:
            raise ValueError(f"duplicate key {k!r}")
        index[k] = record
    return index


def group_by(records: list, key) -> dict:
    """Return a dict from each key to the list of records with that key.

    Groups appear in the order their keys first occur, and records keep
    their order within a group. A key of None is a group like any other.
    """
    key_of = key_function(key)
    groups = {}
    for record in records:
        groups.setdefault(key_of(record), []).append(record)
    return groups


def count_by(records: list, key) -> Counter:
    """Return a Counter of how many records have each key."""
    key_of = key_function(key)
    return Counter([key_of(record) for record in records])


def _join_key(record: dict, on: tuple):
    """Return the record's key as a tuple, or None if any part is missing."""
    key = tuple([record.get(name) for name in on])
    return None if None in key else key


def join(left: list, right: list, on, how: str = "inner",
         suffix: str = "_right") -> list:
    """Match records of left with records of right that have equal keys.

    on is a field name or a tuple of names present in both lists. The
    result has one merged dict per matching pair, in left's order.
    how="inner" keeps only matched left records; how="left" keeps every
    left record, with None for right's fields when nothing matches.
    Missing keys (None) never match. A right field whose name is already
    used in left, other than a key, gets suffix added to its name.
    """
    if how not in ("inner", "left"):
        raise ValueError(f"how must be 'inner' or 'left', not {how!r}")
    on = (on,) if isinstance(on, str) else tuple(on)
    # Build: a hash index from each right key to its row
    # numbers.
    index = {}
    for j, record in enumerate(right):
        key = _join_key(record, on)
        if key is not None:
            index.setdefault(key, []).append(j)
    right_names = [name for name in dict.fromkeys(
        [name for record in right for name in record]) if name not in on]
    # Probe: look up each left key once.
    result = []
    for record in left:
        key = _join_key(record, on)
        matches = index.get(key, []) if key is not None else []
        if not matches and how == "left":
            matches = [None]
        for j in matches:
            merged = dict(record)
            for name in right_names:
                value = None if j is None else right[j].get(name)
                merged[name + suffix if name in record else name] = value
            result.append(merged)
    return result


def normalize_email(email: str) -> str:
    """Return an email address in a form where equal addresses compare equal.

    Strips spaces, folds case, and drops a "+tag" from the local part,
    so " Ana.Chen+news@Example.com" becomes "ana.chen@example.com".
    """
    local, _, domain = email.strip().casefold().partition("@")
    local = local.split("+")[0]
    return f"{local}@{domain}"


def find_duplicates(records: list, key) -> list:
    """Return the groups of two or more records that share a key.

    Each group is a list of records in their original order, and groups
    come in the order of their first record.
    """
    return [group for group in group_by(records, key).values()
            if len(group) > 1]
