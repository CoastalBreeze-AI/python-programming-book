"""Chapter 16 demonstrations: Listings 16.2, 16.3, 16.4, 16.5, 16.6, 16.7,
16.11, 16.12, 16.13.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch16_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 16.2 ----
import cProfile
import pstats

from tinykit.data import make_company


def ticket_customers(tickets):
    """Customers who opened a ticket, in order of their first ticket."""
    seen = []
    for ticket in tickets:
        if ticket["customer_id"] not in seen:
            seen.append(ticket["customer_id"])
    return seen


def cleaned_texts(tickets):
    return [ticket["text"].strip().lower() for ticket in tickets]


def support_report(company):
    tickets = company["tickets"]
    return len(ticket_customers(tickets)), len(cleaned_texts(tickets))


company = make_company()
profiler = cProfile.Profile()
print(profiler.runcall(support_report, company))
stats = pstats.Stats(profiler).strip_dirs().sort_stats("tottime")
stats.print_stats(5)


# ---- Listing 16.3 ----
import tracemalloc

from tinykit.data import make_company

company = make_company()
invoices = company["invoices"]

tracemalloc.start()
# builds a list
total = sum([invoice["amount_cents"] for invoice in invoices])
_, peak_list = tracemalloc.get_traced_memory()
tracemalloc.reset_peak()
# one at a time
total_gen = sum(invoice["amount_cents"] for invoice in invoices)
_, peak_gen = tracemalloc.get_traced_memory()
tracemalloc.stop()

print(f"total {total:,} cents; same with a generator: {total == total_gen}")
print(f"peak with a list:      {peak_list:>9,} bytes")
print(f"peak with a generator: {peak_gen:>9,} bytes")


# ---- Listing 16.4 ----
import statistics
import sys

from tinykit.data import make_company
from tinykit.parallel import close_pairs, measure, name_pairs

pairs = name_pairs(make_company(), 10_000)
times = measure(close_pairs, pairs, repeat=5)
print(f"JIT enabled: {sys._jit.is_enabled()}")
print(f"median {statistics.median(times):.3f} s "
      f"(min {min(times):.3f}, max {max(times):.3f})")


# ---- Listing 16.5 ----
import threading
import time


def wait_for_disk():
    # Stands in for I/O: the thread waits, holding nothing.
    time.sleep(0.2)


def count_down(n=2_000_000):
    # Pure Python work: the thread needs the interpreter
    # throughout.
    while n > 0:
        n -= 1


def run(task, n_tasks, use_threads):
    start = time.perf_counter()
    if use_threads:
        threads = [threading.Thread(target=task) for _ in range(n_tasks)]
        for thread in threads:
            thread.start()
        for thread in threads:
            # Wait until the thread's function returns.
            thread.join()
    else:
        for _ in range(n_tasks):
            task()
    return time.perf_counter() - start


for task in [wait_for_disk, count_down]:
    serial, threaded = run(task, 4, False), run(task, 4, True)
    print(f"{task.__name__:<14} 4 in a row {serial:.2f} s, 4 threads {threaded:.2f} s")


# ---- Listing 16.6 ----
import threading
import time

balance = {"cents": 0}


def deposit(times, lock=None):
    for _ in range(times):
        if lock is None:
            current = balance["cents"]       # read
            # let another thread run
            time.sleep(0)
            balance["cents"] = current + 1   # write
        else:
            # Only one thread at a time runs this block.
            with lock:
                current = balance["cents"]
                time.sleep(0)
                balance["cents"] = current + 1


for lock in [None, threading.Lock()]:
    balance["cents"] = 0
    threads = [threading.Thread(target=deposit, args=(1000, lock)) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    label = "without a lock" if lock is None else "with a lock   "
    print(f"{label}: expected 4000, got {balance['cents']}")


# ---- Listing 16.7 ----
import queue
import threading
from collections import Counter

from tinykit.data import make_company

# A full queue makes the producer wait.
work = queue.Queue(maxsize=100)
counts = Counter()
counts_lock = threading.Lock()


def producer(tickets, n_consumers):
    for ticket in tickets:
        work.put(ticket)
    for _ in range(n_consumers):
        # One "no more work" marker per consumer.
        work.put(None)


def consumer():
    while (ticket := work.get()) is not None:
        urgent = ticket["priority"] == 4
        with counts_lock:
            counts[ticket["category"], urgent] += 1


tickets = make_company()["tickets"]
consumers = [threading.Thread(target=consumer) for _ in range(3)]
for thread in consumers:
    thread.start()
producer(tickets, len(consumers))
for thread in consumers:
    thread.join()
print(sum(counts.values()), "tickets")
for (category, urgent), n in sorted(counts.items()):
    print(f"  {category:<13} {'urgent' if urgent else 'other':<7} {n:>5}")


# ---- Listing 16.11 ----
import asyncio
import time

START = time.perf_counter()


def log(message):
    print(f"{time.perf_counter() - START:5.2f} s  {message}")


async def lookup(customer_id, seconds):
    log(f"ask for {customer_id}")
    # Waits without blocking the event loop.
    await asyncio.sleep(seconds)
    log(f"got {customer_id}")
    return {"customer_id": customer_id, "seconds": seconds}


async def main():
    coroutine = lookup("C00001", 0.1)
    # Calling it ran nothing yet.
    print(type(coroutine).__name__)
    print(await coroutine)
    results = await asyncio.gather(lookup("C00002", 0.3), lookup("C00003", 0.1),
                                   lookup("C00004", 0.2))
    print([r["customer_id"] for r in results])


asyncio.run(main())


# ---- Listing 16.12 ----
import asyncio
import time

active, most_active = 0, 0


async def call_service(customer_id, seconds):
    global active, most_active
    # Safe without a lock: no await between read and write.
    active += 1
    most_active = max(most_active, active)
    try:
        await asyncio.sleep(seconds)
        return customer_id
    finally:
        active -= 1


async def limited(semaphore, customer_id, seconds):
    async with semaphore:  # At most 5 calls inside at once.
        return await call_service(customer_id, seconds)


async def main():
    semaphore = asyncio.Semaphore(5)
    start = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(limited(semaphore, f"C{i:05d}", 0.1))
                 for i in range(1, 21)]
    print(f"{len(tasks)} calls in {time.perf_counter() - start:.2f} s, "
          f"at most {most_active} at once")
    try:
        async with asyncio.timeout(0.15):
            await call_service("C00099", 10)
    except TimeoutError:
        print(f"gave up after 0.15 s; calls still active: {active}")


asyncio.run(main())


# ---- Listing 16.13 ----
import asyncio
import time


def blocking_lookup(seconds):
    # An ordinary blocking call, like urllib's.
    time.sleep(seconds)
    return seconds


async def blocks_the_loop(seconds):
    # No await: nothing else can run meanwhile.
    return blocking_lookup(seconds)


async def main():
    # Warm-up: starts the thread pool.
    await asyncio.to_thread(time.sleep, 0)
    start = time.perf_counter()
    await asyncio.gather(*(blocks_the_loop(0.2) for _ in range(4)))
    print(f"blocking calls in coroutines: {time.perf_counter() - start:.2f} s")
    start = time.perf_counter()
    await asyncio.gather(*(asyncio.to_thread(blocking_lookup, 0.2)
                           for _ in range(4)))
    print(f"the same calls in to_thread:  {time.perf_counter() - start:.2f} s")


asyncio.run(main())
