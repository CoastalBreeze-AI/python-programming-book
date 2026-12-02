"""Chapter 13 lab: Listings 13.20, 13.21.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch13_support_desk_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 13.20 ----
import datetime as dt

from tinykit.structures import simulate_desk

day = dt.datetime(2025, 12, 1)
tickets = [
    {"ticket_id": "A", "opened": day.replace(hour=9), "priority": 1,
     "hours_to_resolve": 3.0},
    {"ticket_id": "B", "opened": day.replace(hour=10), "priority": 2,
     "hours_to_resolve": 1.0},
    {"ticket_id": "C", "opened": day.replace(hour=10, minute=30), "priority": 4,
     "hours_to_resolve": 0.5},
    {"ticket_id": "D", "opened": day.replace(hour=11), "priority": 3,
     "hours_to_resolve": 2.0},
]
for policy in ("fcfs", "priority"):
    print(policy)
    for r in simulate_desk(tickets, agents=1, policy=policy):
        print(f"  {r['ticket_id']} (priority {r['priority']}) opened"
              f" {r['opened']:%H:%M}, started {r['started']:%H:%M},"
              f" finished {r['finished']:%H:%M}, waited {r['wait_hours']:.1f} h")


# ---- Listing 13.21 ----
import time

from tinykit.data import make_company
from tinykit.structures import month_tickets, offered_load, simulate_desk, wait_report

start = time.perf_counter()
december = month_tickets(make_company(), 2022, 12)
print(f"{len(december)} tickets; offered load {offered_load(december, 31 * 24):.2f}"
      " agents")
print(f"{'':12}" + "".join(f"{f'priority {p}':>13}" for p in (4, 3, 2, 1))
      + f"{'all':>7}{'last':>14}")
print(f"{'policy':<9}{'k':>3}" + f"{'mean':>6}{'p90':>7}" * 4 + f"{'mean':>7}"
      f"{'finish':>14}")
for policy in ("priority", "fcfs"):
    for agents in (2, 3, 4):
        records = simulate_desk(december, agents, policy)
        report = wait_report(records)
        cells = "".join(f"{m:>6.1f}{p90:>7.1f}" for _, m, p90 in report.values())
        overall = sum(r["wait_hours"] for r in records) / len(records)
        last = max(r["finished"] for r in records)
        finish = f"{last:%b %d %H:%M}"
        print(f"{policy:<9}{agents:>3}{cells}{overall:>7.1f}{finish:>14}")
print("tickets by priority:", {p: n for p, (n, _, _) in report.items()})
print(f"elapsed {time.perf_counter() - start:.2f} s")
