"""Chapter 11 demonstrations: Listings 11.2, 11.5, 11.8, 11.11, 11.28, 11.31,
11.32.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
It starts with the lab's Listing 11.28, which saves 200,000 events to
out/events.jsonl in the current folder (about a minute); the later listings
read that file.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch11_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 11.2 ----
class Countdown:
    """An iterator over n, n - 1, ..., 1. It can be used only once."""

    def __init__(self, n: int) -> None:
        self.n = n

    def __iter__(self) -> "Countdown":
        return self

    def __next__(self) -> int:
        if self.n <= 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1


class Playlist:
    """An iterable of title ids. Each loop over it gets a fresh iterator."""

    def __init__(self, title_ids: list[str]) -> None:
        self._title_ids = list(title_ids)

    def __iter__(self):
        # a new list_iterator each time
        return iter(self._title_ids)


launch = Countdown(3)
print("first loop: ", list(launch))
print("second loop:", list(launch))
weekend = Playlist(["M0031", "M0028", "M0139"])
print("first loop: ", list(weekend))
print("second loop:", list(weekend))


# ---- Listing 11.5 ----
from collections.abc import Iterator


def countdown(n: int) -> Iterator[int]:
    """Yield n, n - 1, ..., 1."""
    while n > 0:
        yield n
        n -= 1


class Playlist:
    """An iterable of title ids. Each loop over it gets a fresh generator."""

    def __init__(self, title_ids: list[str]) -> None:
        self._title_ids = list(title_ids)

    def __iter__(self) -> Iterator[str]:
        for title_id in self._title_ids:
            yield title_id


print(list(countdown(3)), list(countdown(0)))
weekend = Playlist(["M0031", "M0028", "M0139"])
print(list(weekend), list(weekend))


# ---- Listing 11.8 ----
from itertools import islice

from tinykit.data import stream_events


def source(n):
    for event in islice(stream_events(), n):
        print(f"source  yields {event['action']:<5} for {event['customer_id']}")
        yield event


def stops(events):
    for event in events:
        if event["action"] == "stop":
            print("stops   passes it on")
            yield event


def labels(events):
    for event in events:
        yield f"{event['customer_id']} stopped at {event['time']:%H:%M:%S}"


pipeline = labels(stops(source(6)))
print("pipeline built; nothing has run yet")
for label in pipeline:
    print("consumer got", label)


# ---- Listing 11.11 ----
import contextlib
import tempfile
from pathlib import Path


def read_lines(path):
    """Yield the lines of a text file, reporting when the file is closed."""
    file = open(path, encoding="utf-8")
    try:
        for line in file:
            yield line.rstrip("\n")
    finally:
        file.close()
        print("  file closed")


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "log.txt"
    path.write_text("first\nsecond\nthird\n", encoding="utf-8")

    lines = read_lines(path)
    print(next(lines), "| the generator is suspended, the file still open")
    lines.close()

    with contextlib.closing(read_lines(path)) as lines:
        for line in lines:
            print(line, "| leaving the loop early")
            break
    print("after the with statement")


# ---- Listing 11.28 ----
from pathlib import Path

from tinykit.data import stream_events
from tinykit.stream import batched_write, take, timed


@timed
def save_stream(path, n):
    """Write the first n events of the stream to path; return the count."""
    return batched_write(take(stream_events(), n), path, size=5000)


path = Path("out") / "events.jsonl"
path.parent.mkdir(exist_ok=True)
count = save_stream(path, 200_000)
print(f"wrote {count:,} events, {path.stat().st_size:,} bytes")
print(f"save_stream took {save_stream.seconds[-1]:.1f} seconds")
print(path.read_text(encoding="utf-8").splitlines()[0])


# ---- Listing 11.31 ----
import random
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from tinykit.stream import read_events, sessions


def reservoir_sample(items: Iterable, k: int, rng: random.Random) -> list:
    """Return k items chosen uniformly at random from items, in one pass.

    This is Algorithm R: keep the first k items, then let item t (counting
    from 1) replace a random slot with probability k / t.
    """
    sample = []
    for t, item in enumerate(items, start=1):
        if t <= k:
            sample.append(item)
        else:
            j = rng.randrange(t)  # 0 <= j < t
            if j < k:
                sample[j] = item
    return sample


# Check uniformity: each of 10 items should appear in about 3/10
# of samples.
rng = random.Random(11)
trials = 100_000
hits = Counter()
for _ in range(trials):
    hits.update(reservoir_sample(range(10), 3, rng))
print(" ".join(f"{hits[i] / trials:.3f}" for i in range(10)))

# Five sessions chosen uniformly from all finished sessions, in
# one pass.
path = Path("out") / "events.jsonl"
for s in reservoir_sample(sessions(read_events(path)), 5, random.Random(7)):
    print(s["customer_id"], s["title_id"], s["device"], f"{s['start']:%d %H:%M}",
          s["seconds"])


# ---- Listing 11.32 ----
from collections import Counter
from collections.abc import Hashable, Iterable
from pathlib import Path

from tinykit.stream import read_events


def misra_gries(items: Iterable[Hashable], k: int) -> tuple[dict, int]:
    """Return (counters, n): at most k - 1 counters that undercount each item.

    Every item that occurs more than n / k times among the n items is
    among the keys, and each estimate is at most n / k below the truth.
    """
    counters: dict = {}
    n = 0
    for item in items:
        n += 1
        if item in counters:
            counters[item] += 1
        elif len(counters) < k - 1:
            counters[item] = 1
        else:
            # Decrement step: item and k - 1 counted items
            # cancel out.
            for key in list(counters):
                counters[key] -= 1
                if counters[key] == 0:
                    del counters[key]
    return counters, n


path = Path("out") / "events.jsonl"
k = 8
pairs = ((e["device"], e["action"]) for e in read_events(path))
estimates, n = misra_gries(pairs, k)
exact = Counter((e["device"], e["action"]) for e in read_events(path))
print(f"n = {n:,}, k = {k}: error at most n/k = {n / k:,.0f}, and at most "
      f"(n - sum of counters)/k = {(n - sum(estimates.values())) / k:,.0f}")
for item, true in exact.most_common():
    guess = estimates.get(item, 0)
    line = (f"{item[0]:>8} {item[1]:<6} true {true:>6,}  estimate {guess:>6,}"
            f"  under by {true - guess:>6,}")
    print(line + ("  heavy" if true > n / k else ""))
