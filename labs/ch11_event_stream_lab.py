"""Chapter 11 lab: Listings 11.28, 11.29, 11.30.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch11_event_stream_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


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


# ---- Listing 11.29 ----
import time
from collections import Counter
from pathlib import Path

from tinykit.data import make_catalog
from tinykit.stream import read_events, sessions, top_titles, window_counts

path = Path("out") / "events.jsonl"
start = time.perf_counter()

# A generator is used up after one pass, so each question
# rereads the file.
actions = Counter(event["action"] for event in read_events(path))
print("actions:", dict(actions))

by_device = Counter(s["device"] for s in sessions(read_events(path)))
total = by_device.total()
print(f"{total:,} finished sessions")
for device, n in by_device.most_common():
    print(f"  {device:<8} {n:>6,}  {n / total:6.1%}")

busiest = max(window_counts(read_events(path), 5), key=lambda pair: pair[1])
print(f"busiest 5-minute window: {busiest[0]:%Y-%m-%d %H:%M}, {busiest[1]} events")

catalog = {title["title_id"]: title for title in make_catalog()}
print("top titles by sessions:")
for title_id, n in top_titles(sessions(read_events(path)), 5):
    title = catalog[title_id]
    print(f"  {title_id}  {title['title']:<28} {title['kind']:<7} {n}")
print(f"four passes took {time.perf_counter() - start:.1f} seconds")


# ---- Listing 11.30 ----
import tracemalloc
from collections import Counter

from tinykit.data import stream_events
from tinykit.stream import sessions, take


def devices_from_list(n):
    """Materialize n events in a list, then count sessions by device."""
    events = list(take(stream_events(), n))
    return Counter(s["device"] for s in sessions(events))


def devices_lazily(n):
    """Count sessions by device, pulling n events through the pipeline."""
    return Counter(s["device"] for s in sessions(take(stream_events(), n)))


def peak_kib(func, n):
    """Return func(n) and the peak traced memory, in KiB, while it ran."""
    tracemalloc.start()
    try:
        result = func(n)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return result, peak / 1024


for n in (5_000, 10_000, 20_000):
    eager, eager_kib = peak_kib(devices_from_list, n)
    lazy, lazy_kib = peak_kib(devices_lazily, n)
    assert eager == lazy
    print(f"{n:>6,} events: list {eager_kib:6,.0f} KiB, pipeline {lazy_kib:4,.0f} KiB")
