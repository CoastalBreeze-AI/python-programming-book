"""Chapter 15 demonstrations: Listings 15.4, 15.6, 15.8, 15.14, 15.16, 15.17,
15.18, 15.27.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains tests/ too: Listing 15.14 runs the
Chapter 15 tests.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch15_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 15.4 ----
"""Retrying an action that can fail for a while, such as a payment call."""
import time


def retry(action, attempts=3, delay=0.5, sleep=time.sleep):
    """Calls action() until it succeeds, up to `attempts` times.

    Waits delay, then 2 * delay, and so on between attempts. Passing sleep lets a
    test run without waiting.
    """
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except ConnectionError:
            if attempt == attempts:
                raise
            sleep(delay * 2 ** (attempt - 1))


# ---- Listing 15.6 ----
import datetime as dt
import random


def add_months(day: dt.date, n: int) -> dt.date:
    """Returns the date n months after day (a billing day, so day.day <= 28)."""
    year = day.year + (day.month + n) // 12
    month = (day.month + n) % 12
    return day.replace(year=year, month=month)


def months_apart(a: dt.date, b: dt.date) -> int:
    """The number of calendar months from a to b."""
    return (b.year - a.year) * 12 + (b.month - a.month)


rng = random.Random(0)
for run in range(1, 201):
    day = dt.date(rng.randint(2020, 2025), rng.randint(1, 12), rng.randint(1, 28))
    n = rng.randint(0, 120)
    try:
        later = add_months(day, n)
        assert months_apart(day, later) == n, f"{later} is not {n} months later"
        assert later.day == day.day, f"{later} moved the day of the month"
    except Exception as exc:
        print(f"run {run}: add_months({day}, {n}) raised {type(exc).__name__}: {exc}")
        break
else:
    print("all 200 runs passed")


# ---- Listing 15.8 ----
import logging
import sys

from tinykit.data import make_company

# in a module: logging.getLogger(__name__)
log = logging.getLogger("tinykit.audit")


def late_invoices(company: dict, days: int) -> list[str]:
    """Ids of invoices paid more than `days` days after they were issued."""
    late = []
    for inv in company["invoices"]:
        if inv["paid_date"] is None:
            log.debug("%s has no paid date", inv["invoice_id"])
        elif (inv["paid_date"] - inv["invoice_date"]).days > days:
            late.append(inv["invoice_id"])
    log.info("%d of %d invoices paid more than %d days late",
             len(late), len(company["invoices"]), days)
    if len(late) > 0.03 * len(company["invoices"]):
        log.warning("late payments are above 3 percent")
    return late


# the default stream is sys.stderr
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter("%(levelname)-7s %(name)s: %(message)s"))
log.addHandler(handler)
# DEBUG would also print 407 "no paid date" lines
log.setLevel(logging.INFO)

company = make_company()
late = late_invoices(company, days=14)
print("first late invoice:", late[0])


# ---- Listing 15.14 ----
import subprocess
import sys


def run_tests(module: str, timeout: float = 60) -> str:
    """Runs one test module in a fresh interpreter and returns a one-line verdict."""
    try:
        done = subprocess.run([sys.executable, "-m", "unittest", module],
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"{module}: TIMED OUT after {timeout} s"
    # unittest reports on stderr
    last = done.stderr.strip().splitlines()[-1]
    return f"{module}: exit status {done.returncode}, {last}"


print(run_tests("tests.test_ch15"))
print(run_tests("tests.test_nonexistent"))

try:
    subprocess.run([sys.executable, "-c", "while True: pass"], timeout=1)
except subprocess.TimeoutExpired as exc:
    print(f"stopped after {exc.timeout} s:", exc.cmd[-1])


# ---- Listing 15.16 ----
import pickle


class Invoice:
    """Looks like data. Its __reduce__ tells pickle how to rebuild it."""

    def __reduce__(self):
        # pickle will call print(...) while loading; an attacker
        # would call
        # os.system or anything else instead.
        return (print, ("this ran while the file was being loaded",))


payload = pickle.dumps(Invoice())
print(len(payload), "bytes")
result = pickle.loads(payload)
print("loads returned", result)


# ---- Listing 15.17 ----
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE customers (id TEXT, email TEXT)")
db.executemany("INSERT INTO customers VALUES (?, ?)",
               [("C00001", "ana.lopez@example.com"), ("C00002", "li.wei@example.org")])

wanted = "nobody' OR '1'='1"  # typed into a search box

unsafe = f"SELECT id FROM customers WHERE email = '{wanted}'"
print("pasted into SQL:", db.execute(unsafe).fetchall())

safe = "SELECT id FROM customers WHERE email = ?"
print("as a parameter: ", db.execute(safe, (wanted,)).fetchall())


# ---- Listing 15.18 ----
import tempfile
from pathlib import Path


def safe_path(root: Path, name: str) -> Path:
    """Resolves name inside root, refusing any path that escapes root."""
    root = root.resolve()
    target = (root / name).resolve()
    if not target.is_relative_to(root):
        raise PermissionError(f"{name!r} is outside the workspace")
    return target


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    print(safe_path(root, "reports/2025.csv").relative_to(root.resolve()))
    for name in ["../secrets.txt", "reports/../../secrets.txt"]:
        try:
            safe_path(root, name)
        except PermissionError as exc:
            print("refused:", exc)


# ---- Listing 15.27 ----
# "int", "bool", "?" (dynamic), or ("->", argument, result)
type Type = str | tuple


def consistent(a: Type, b: Type) -> bool:
    """a ~ b: the types are equal wherever both are known."""
    if a == "?" or b == "?":
        return True
    if isinstance(a, tuple) and isinstance(b, tuple):
        return consistent(a[1], b[1]) and consistent(a[2], b[2])
    return a == b


def check(e: tuple, env: dict[str, Type], casts: list[str]) -> Type:
    """The type of e, or TypeError. Records each cast between ? and a known type."""
    def need(actual: Type, wanted: Type, where: str) -> None:
        if not consistent(actual, wanted):
            raise TypeError(f"{where}: {actual} is not {wanted}")
        if actual != wanted:
            casts.append(f"{where}: {actual} => {wanted}")

    match e:
        case ("lit", value):
            return "bool" if isinstance(value, bool) else "int"
        case ("var", name):
            return env[name]
        case ("add", left, right):
            need(check(left, env, casts), "int", "left of +")
            need(check(right, env, casts), "int", "right of +")
            return "int"
        case ("fun", name, annotation, body):
            return ("->", annotation, check(body, env | {name: annotation}, casts))
        case ("app", fn, arg):
            fn_type, arg_type = check(fn, env, casts), check(arg, env, casts)
            if fn_type == "?":
                need(fn_type, ("->", arg_type, "?"), "function")
                return "?"
            need(arg_type, fn_type[1], "argument")
            return fn_type[2]
    raise ValueError(f"not an expression: {e!r}")


def inc(t: Type) -> tuple:
    """fun x:t. x+1"""
    return ("fun", "x", t, ("add", ("var", "x"), ("lit", 1)))


programs = {"(fun x:int. x+1) 41": ("app", inc("int"), ("lit", 41)),
            "(fun x:?. x+1) 41": ("app", inc("?"), ("lit", 41)),
            "(fun x:?. x+1) true": ("app", inc("?"), ("lit", True)),
            "(fun x:int. x+1) true": ("app", inc("int"), ("lit", True)),
            "fun f:?. f 3": ("fun", "f", "?", ("app", ("var", "f"), ("lit", 3)))}
for text, program in programs.items():
    casts: list[str] = []
    try:
        result = check(program, {}, casts)
    except TypeError as exc:
        result = f"rejected ({exc})"
    print(f"{text:<23} {result}" + (f"  casts: {'; '.join(casts)}" if casts else ""))
