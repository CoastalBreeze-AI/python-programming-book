"""Chapter 16 lab: Listings 16.16, 16.18, 16.20.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch16_concurrency_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 16.16 ----
from tinykit.data import make_company
from tinykit.parallel import (measure, profile_call, revenue_by_region,
                              revenue_by_region_slow)

company = make_company()
report, rows = profile_call(revenue_by_region_slow, company, 2025, top=4)
print(report)
for name, calls, share in rows:
    print(f"  {share:6.1%} {calls:>7} calls  {name}")

slow = min(measure(revenue_by_region_slow, company, 2025, repeat=3))
fast = min(measure(revenue_by_region, company, 2025, repeat=3))
print(f"same report: {revenue_by_region(company, 2025) == report}")
print(f"slow {slow:.3f} s, fast {fast:.4f} s, {slow / fast:.0f} times faster")


# ---- Listing 16.18 ----
import statistics

from tinykit.data import make_company
from tinykit.parallel import chunked, close_pairs, measure, name_pairs, time_pool


def main():
    pairs = name_pairs(make_company(), 40_000)
    chunks = chunked(pairs, 2_500)
    serial = statistics.median(measure(close_pairs, pairs, repeat=3))
    print(f"{close_pairs(pairs)} close pairs among {len(pairs):,}")
    print(f"{'how':<16}{'startup s':>10}{'median s':>10}{'speedup':>9}")
    print(f"{'serial':<16}{0:>10.2f}{serial:>10.2f}{1:>9.2f}")
    for kind in ["threads", "processes"]:
        startup, times = time_pool(kind, close_pairs, chunks, workers=4)
        median = statistics.median(times)
        print(f"{kind + ', 4':<16}{startup:>10.2f}{median:>10.2f}"
              f"{serial / median:>9.2f}")


if __name__ == "__main__":
    main()


# ---- Listing 16.20 ----
import asyncio
import json
import time
import urllib.error

from tinykit.data import make_company
from tinykit.parallel import (fetch_async, fetch_customer, fetch_serial,
                              fetch_threaded, running_service)

company = make_company()
ids = [customer["customer_id"] for customer in company["customers"][:40]]
with running_service(company, delay=0.05) as url:
    print(fetch_customer(url, "C00002"))
    clients = {"serial": lambda: fetch_serial(url, ids),
               "threads, 8": lambda: fetch_threaded(url, ids, workers=8),
               "asyncio, 8": lambda: asyncio.run(fetch_async(url, ids, limit=8))}
    for name, fetch in clients.items():
        start = time.perf_counter()
        rows = fetch()
        elapsed = time.perf_counter() - start
        in_order = [row["customer_id"] for row in rows] == ids
        print(f"{name:<11} {len(rows)} customers in {elapsed:.2f} s, "
              f"in order: {in_order}")
    try:
        fetch_customer(url, "C99999")
    except urllib.error.HTTPError as error:
        print("C99999:", error.code, json.load(error)["error"])
print("server stopped")
