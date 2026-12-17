"""Chapter 16 demonstration: Listing 16.10.

Generated from the chapter, so it matches the printed code.
It starts worker processes, which import this file, so it has to be a script
of its own.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/separate/process_chunks.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


# ---- Listing 16.10 ----
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from tinykit.data import make_company
from tinykit.parallel import chunked, close_pairs, name_pairs


def main():
    pairs = name_pairs(make_company(), 40_000)
    chunks = chunked(pairs, 5_000)
    start = time.perf_counter()
    print(f"serial:    {close_pairs(pairs)} close pairs "
          f"in {time.perf_counter() - start:.2f} s")
    start = time.perf_counter()
    found, finish_order = {}, []
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(close_pairs, chunk): i for i, chunk in enumerate(chunks)}
        for future in as_completed(futures):
            found[futures[future]] = future.result()
            finish_order.append(futures[future])
    print(f"processes: {sum(found.values())} close pairs "
          f"in {time.perf_counter() - start:.2f} s")
    print("chunks finished in the order", finish_order)


# Required: each worker process imports this file.
if __name__ == "__main__":
    main()
