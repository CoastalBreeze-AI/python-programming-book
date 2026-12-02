"""Measuring and speeding up programs: profiles, pools, and a slow service (Chapter 16).

Profiles a call, times it honestly, runs work serially or in thread and process
pools, and starts a local HTTP service that answers slowly, so that clients
built with threads and with asyncio can be compared on any laptop.
"""
import asyncio
import contextlib
import cProfile
import functools
import json
import pstats
import random
import threading
import time
import urllib.request
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


def measure(fn: Callable, *args: Any, repeat: int = 5, warmup: int = 1,
            **kwargs: Any) -> list[float]:
    """Calls fn(*args, **kwargs) warmup + repeat times; returns the last repeat
    wall-clock times in seconds. Report their median, not their minimum alone."""
    times = []
    for i in range(warmup + repeat):
        start = time.perf_counter()
        fn(*args, **kwargs)
        if i >= warmup:
            times.append(time.perf_counter() - start)
    return times


def profile_call(fn: Callable, *args: Any, top: int = 5,
                 **kwargs: Any) -> tuple[Any, list[tuple[str, str, float]]]:
    """Runs fn under cProfile; returns (result, rows) for the top functions.

    Each row is (name, calls, share of total time), sorted by tottime.
    """
    profiler = cProfile.Profile()
    result = profiler.runcall(fn, *args, **kwargs)
    profile = pstats.Stats(profiler).get_stats_profile()
    total = sum(f.tottime for f in profile.func_profiles.values()) or 1.0
    ranked = sorted(profile.func_profiles.items(), key=lambda kv: -kv[1].tottime)
    rows = [(name, f.ncalls, f.tottime / total) for name, f in ranked[:top]]
    return result, rows


def region_of(customers: list[dict], customer_id: str) -> str:
    """Returns a customer's region by searching the list from the start."""
    for customer in customers:
        if customer["customer_id"] == customer_id:
            return customer["region"]
    raise KeyError(customer_id)


def revenue_by_region_slow(company: dict, year: int) -> dict[str, int]:
    """Invoiced cents by region for one year. Quadratic: a search per invoice."""
    totals: dict[str, int] = {}
    for invoice in company["invoices"]:
        if invoice["invoice_date"].year == year:
            region = region_of(company["customers"], invoice["customer_id"])
            totals[region] = totals.get(region, 0) + invoice["amount_cents"]
    return dict(sorted(totals.items()))


def revenue_by_region(company: dict, year: int) -> dict[str, int]:
    """The same report in linear time: one dict built once, then lookups."""
    region = {c["customer_id"]: c["region"] for c in company["customers"]}
    totals: dict[str, int] = {}
    for invoice in company["invoices"]:
        if invoice["invoice_date"].year == year:
            key = region[invoice["customer_id"]]
            totals[key] = totals.get(key, 0) + invoice["amount_cents"]
    return dict(sorted(totals.items()))


def edit_distance(a: str, b: str) -> int:
    """Levenshtein distance with two rows (repeats Chapter 12 on purpose)."""
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (ca != cb)))
        previous = current
    return previous[-1]


def name_pairs(company: dict, n: int, seed: int = 0) -> list[tuple[str, str]]:
    """Returns n random pairs of customer names, the input of a CPU-bound task."""
    rng = random.Random(seed)
    names = [c["name"] for c in company["customers"]]
    return [(rng.choice(names), rng.choice(names)) for _ in range(n)]


def close_pairs(pairs: list[tuple[str, str]], max_distance: int = 3) -> int:
    """Counts pairs within max_distance edits: pure Python, CPU-bound work."""
    return sum(edit_distance(a, b) <= max_distance for a, b in pairs)


def chunked(items: list, size: int) -> list[list]:
    """Splits items into lists of at most size items, in order."""
    return [items[i:i + size] for i in range(0, len(items), size)]


def map_with(kind: str, fn: Callable, chunks: list, workers: int = 4) -> list:
    """Returns [fn(c) for c in chunks], computed serially or in a pool.

    kind is "serial", "threads", or "processes". With processes, fn and the
    chunks must be picklable, and fn must be importable from a module, so call
    this from under an if __name__ == "__main__": guard.
    """
    if kind == "serial":
        return [fn(chunk) for chunk in chunks]
    pools = {"threads": ThreadPoolExecutor, "processes": ProcessPoolExecutor}
    if kind not in pools:
        raise ValueError(f"kind must be serial, threads, or processes, not {kind!r}")
    with pools[kind](max_workers=workers) as pool:
        return list(pool.map(fn, chunks))


def time_pool(kind: str, fn: Callable, chunks: list, workers: int = 4,
              repeat: int = 3) -> tuple[float, list[float]]:
    """Times pool.map(fn, chunks) in a warm pool; returns (startup, run times).

    Every worker first sleeps at the same time, which forces all to start.
    """
    pools = {"threads": ThreadPoolExecutor, "processes": ProcessPoolExecutor}
    start = time.perf_counter()
    with pools[kind](max_workers=workers) as pool:
        list(pool.map(time.sleep, [0.2] * workers))
        startup = time.perf_counter() - start - 0.2
        times = measure(lambda: list(pool.map(fn, chunks)), repeat=repeat, warmup=0)
    return startup, times


@contextlib.contextmanager
def running_service(company: dict, delay: float = 0.05) -> Iterator[str]:
    """Runs a slow customer service on 127.0.0.1 in a thread; yields its URL.

    GET /customers/<id> waits delay seconds, then returns JSON, or 404.
    """
    customers = {c["customer_id"]: c for c in company["customers"]}
    plans = {s["customer_id"]: s["plan"] for s in company["subscriptions"]}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            # Stands in for a database query or a far server.
            time.sleep(delay)
            customer_id = self.path.removeprefix("/customers/")
            if self.path.startswith("/customers/") and customer_id in customers:
                c = customers[customer_id]
                status, payload = 200, {"customer_id": customer_id,
                                        "name": c["name"], "region": c["region"],
                                        "plan": plans[customer_id]}
            else:
                status, payload = 404, {"error": f"no such path: {self.path}"}
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: Any) -> None:
            pass  # Keep the console quiet.

    # Port 0: any free port.
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        yield f"http://{host}:{port}"
    finally:
        # Stops serve_forever and waits for it to return.
        server.shutdown()
        server.server_close()
        thread.join()


def fetch_customer(base_url: str, customer_id: str, timeout: float = 5.0) -> dict:
    """Gets one customer from the service; raises urllib.error.HTTPError on 404."""
    url = f"{base_url}/customers/{customer_id}"
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.load(response)


def fetch_serial(base_url: str, ids: list[str]) -> list[dict]:
    """Fetches customers one after another."""
    return [fetch_customer(base_url, customer_id) for customer_id in ids]


def fetch_threaded(base_url: str, ids: list[str], workers: int = 8) -> list[dict]:
    """Fetches customers with a thread pool; results keep the order of ids."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(functools.partial(fetch_customer, base_url), ids))


async def fetch_async(base_url: str, ids: list[str], limit: int = 8) -> list[dict]:
    """Fetches customers from asyncio, at most limit at a time.

    urllib blocks, so each call runs in asyncio.to_thread; the task group
    cancels the remaining requests if one fails.
    """
    semaphore = asyncio.Semaphore(limit)

    async def one(customer_id: str) -> dict:
        async with semaphore:
            return await asyncio.to_thread(fetch_customer, base_url, customer_id)

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(one(customer_id)) for customer_id in ids]
    return [task.result() for task in tasks]


def amdahl_speedup(serial_fraction: float, workers: int) -> float:
    """Amdahl's law: the speedup of a fixed job when only part of it parallelizes."""
    return 1 / (serial_fraction + (1 - serial_fraction) / workers)


def gustafson_speedup(serial_fraction: float, workers: int) -> float:
    """Gustafson's law: the scaled speedup when the job grows with the workers."""
    return workers - serial_fraction * (workers - 1)


def fit_serial_fraction(times: dict[int, float]) -> float:
    """Least-squares serial fraction s from {workers: seconds}, which must include 1.

    Amdahl's model says T(p) / T(1) = s + (1 - s) / p. With x = 1 - 1/p and
    y = T(p) / T(1) - 1/p, that is y = s * x, a line through the origin.
    """
    if 1 not in times:
        raise ValueError("times must include a run with 1 worker")
    xs = [1 - 1 / p for p in times if p > 1]
    ys = [times[p] / times[1] - 1 / p for p in times if p > 1]
    if not xs:
        raise ValueError("times must include a run with more than 1 worker")
    return sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
