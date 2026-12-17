"""Chapter 16 demonstration: Listing 16.22.

Generated from the chapter, so it matches the printed code.
It starts worker processes, which import this file, so it has to be a script
of its own. It takes about 15 seconds or more.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/separate/process_speedup.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


# ---- Listing 16.22 ----
import statistics

from tinykit.data import make_company
from tinykit.parallel import (amdahl_speedup, chunked, close_pairs,
                              fit_serial_fraction, name_pairs, time_pool)


def main():
    chunks = chunked(name_pairs(make_company(), 40_000), 2_500)
    times = {}
    for workers in [1, 2, 4, 8]:
        _, runs = time_pool("processes", close_pairs, chunks, workers, repeat=5)
        times[workers] = statistics.median(runs)
    s = fit_serial_fraction(times)
    print(f"fitted serial fraction s = {s:.3f}")
    print(f"{'workers':>7} {'median s':>9} {'speedup':>8} {'Amdahl':>7} "
          f"{'efficiency':>10}")
    for workers, t in times.items():
        speedup = times[1] / t
        print(f"{workers:>7} {t:>9.3f} {speedup:>8.2f} "
              f"{amdahl_speedup(s, workers):>7.2f} {speedup / workers:>10.2f}")


if __name__ == "__main__":
    main()
