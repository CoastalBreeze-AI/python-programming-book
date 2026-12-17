"""Chapter 8 demonstrations: Listings 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.9, 8.12,
8.13, 8.14, 8.15, 8.17, 8.18, 8.29.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch08_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 8.1 ----
import tempfile
from pathlib import Path

# a scratch folder, removed at the end
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "payments.txt"

    file = open(path, "w", encoding="utf-8")
    print("characters written:", file.write("Zoë paid late\n"))
    file.write("Björn paid on time\n")
    file.close()

    file = open(path, "a", encoding="utf-8")
    file.write("Peña has not paid\n")
    file.close()

    file = open(path, encoding="utf-8")
    print(repr(file.read()))
    file.close()

    file = open(path, encoding="utf-8")
    print(repr(file.readline()))
    for number, line in enumerate(file, start=2):
        print(number, line.rstrip("\n"))
    file.close()

    try:
        open(path, "x", encoding="utf-8")
    except FileExistsError as error:
        print("mode 'x' refused:", type(error).__name__)


# ---- Listing 8.2 ----
import tempfile
from pathlib import Path

text = "Zoë\nPeña\n"
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "names.txt"

    file = open(path, "w", encoding="utf-8")
    file.write(text)
    file.close()
    data = path.read_bytes()
    print(len(text), "characters became", len(data), "bytes:", data)

    # no translation
    file = open(path, "w", encoding="utf-8", newline="")
    file.write(text)
    file.close()
    data = path.read_bytes()
    print(len(text), "characters became", len(data), "bytes:", data)

    file = open(path, "rb")
    print("first 3 bytes:", file.read(3))
    file.close()
    print("read as Latin-1:", repr(path.read_text(encoding="latin-1")))
    try:
        path.read_text(encoding="ascii")
    except UnicodeDecodeError as error:
        print("read as ASCII:", error)


# ---- Listing 8.3 ----
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    exports = root / "exports" / "2025"
    exports.mkdir(parents=True)
    for month in ("01", "02", "03"):
        (exports / f"invoices-{month}.csv").write_text("invoice_id\n",
                                                       encoding="utf-8")
    (exports / "README.txt").write_text("Monthly exports.\n", encoding="utf-8")

    path = exports / "invoices-02.csv"
    print(path.name, path.stem, path.suffix, path.parent.name)
    print(path.relative_to(root).as_posix())
    print(path.exists(), (exports / "invoices-12.csv").exists(), exports.is_dir())
    print(path.with_suffix(".json").name)
    for found in sorted(exports.glob("*.csv")):
        print(" ", found.relative_to(root).as_posix())


# ---- Listing 8.4 ----
import tempfile
from pathlib import Path


def naive_inside(root, name):
    """Compare strings: looks right, and is wrong."""
    return str((root / name).resolve()).startswith(str(root.resolve()))


def safe_inside(root, name):
    """Compare path components after resolving the path."""
    return (root / name).resolve().is_relative_to(root.resolve())


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder) / "work"
    root.mkdir()
    (Path(folder) / "work2").mkdir()
    names = ["report.csv", "drafts/../report.csv", "../secret.txt",
             "../work2/stolen.csv", "/etc/passwd"]
    print(f"{'name':<22} {'naive':<6} safe")
    for name in names:
        print(f"{name:<22} {naive_inside(root, name)!s:<6} {safe_inside(root, name)}")


# ---- Listing 8.5 ----
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "log.txt"
    try:
        with open(path, "w", encoding="utf-8") as file:
            file.write("first line\n")
            raise RuntimeError("failed halfway")
    except RuntimeError as error:
        print("caught:", error)
    print("closed:", file.closed)
    print("contents:", repr(path.read_text(encoding="utf-8")))

    copy = Path(folder) / "copy.txt"
    with (open(path, encoding="utf-8") as source,
          open(copy, "w", encoding="utf-8") as target):
        target.write(source.read().upper())
    print("copy:", repr(copy.read_text(encoding="utf-8")))


# ---- Listing 8.6 ----
import contextlib


@contextlib.contextmanager
def logged_step(name, log):
    """Record in log when a step starts and ends, even if it fails."""
    log.append(f"start {name}")
    try:
        # the with block runs here; 'as' receives this value
        yield len(log)
    finally:
        log.append(f"end {name}")


log = []
with logged_step("load", log) as position:
    log.append(f"  loading (log had {position} entry)")
try:
    with logged_step("parse", log):
        log.append("  parsing")
        int("n/a")
        log.append("  never reached")
except ValueError as error:
    log.append(f"  failed: {error}")
print("\n".join(log))


# ---- Listing 8.9 ----
import tempfile
from pathlib import Path


def read_count(path):
    """Read a whole number from a file, reporting each step."""
    try:
        text = path.read_text(encoding="utf-8")
        count = int(text)
    except FileNotFoundError:
        print("  except: no such file")
        return None
    except ValueError as error:
        print(f"  except: {error}")
        return None
    else:
        print("  else: parsed", count)
        return count
    finally:
        print("  finally: done with", path.name)


with tempfile.TemporaryDirectory() as folder:
    good = Path(folder) / "good.txt"
    good.write_text("42\n", encoding="utf-8")
    bad = Path(folder) / "bad.txt"
    bad.write_text("forty-two\n", encoding="utf-8")
    for path in (good, bad, Path(folder) / "missing.txt"):
        print(path.name, "->", read_count(path))


# ---- Listing 8.12 ----
import time


class FetchError(Exception):
    """Fetching an export failed."""


class TransientFetchError(FetchError):
    """A failure that may go away by itself, such as a timeout."""


class PermanentFetchError(FetchError):
    """A failure that retrying can't fix, such as a missing export."""


def with_retries(action, attempts=4, sleep=time.sleep, base=0.5):
    """Call action(), retrying transient failures with exponential backoff."""
    for attempt in range(attempts):
        try:
            return action()
        except TransientFetchError as error:
            if attempt == attempts - 1:
                # out of attempts: let the caller see the last
                # failure
                raise
            delay = base * 2 ** attempt
            print(f"  attempt {attempt + 1} failed ({error}); waiting {delay} s")
            sleep(delay)


def scripted(outcomes):
    """Return an action that raises or returns each outcome in turn."""
    remaining = list(outcomes)

    def action():
        outcome = remaining.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome
    return action


waits = []  # a fake sleep that records instead of waiting
flaky = scripted([TransientFetchError("timed out"), TransientFetchError("timed out"),
                  "41 rows"])
print("result:", with_retries(flaky, sleep=waits.append))
print("waited:", waits)

missing = scripted([PermanentFetchError("no export for 2025-13")])
try:
    with_retries(missing, sleep=waits.append)
except FetchError as error:
    print("gave up at once:", type(error).__name__, "-", error)
print("waited:", waits)


# ---- Listing 8.13 ----
import tempfile
from pathlib import Path


def read_lbyl(path, meanwhile):
    """Look before you leap: check, then act."""
    if path.exists():
        # another program runs between the check and the act
        meanwhile()
        return path.read_text(encoding="utf-8")
    return None


def read_eafp(path, meanwhile):
    """Easier to ask forgiveness than permission: act, then handle failure."""
    meanwhile()
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "export.csv"
    for read in (read_eafp, read_lbyl):
        path.write_text("customer_id\n", encoding="utf-8")
        try:
            print(read.__name__, "->", repr(read(path, meanwhile=path.unlink)))
        except FileNotFoundError as error:
            print(read.__name__, "-> crashed:", type(error).__name__)


# ---- Listing 8.14 ----
import csv
import io

from tinykit.data import raw_customer_export

text = raw_customer_export()
# file line 36, counting the header as line 1
line = text.splitlines()[35]
print(line)
print(len(line.split(",")), "fields by split(',')")
row = list(csv.reader([line]))[0]
print(len(row), "fields by csv.reader; name is", repr(row[1]))

rows = list(csv.DictReader(io.StringIO(text)))
print(len(rows), "data rows")
print(rows[1])
print(sorted({type(value).__name__ for row in rows for value in row.values()}))


# ---- Listing 8.15 ----
import csv
import io

buffer = io.StringIO()
writer = csv.writer(buffer)
writer.writerow(["customer_id", "name", "note", "cents", "end_date"])
writer.writerow(["C00034", "Nguyen, Ximena", 'said "cancel"', 2999, None])
writer.writerow(["C00035", "Valdez, Quinn", "two\nlines", 6998, ""])
print(repr(buffer.getvalue()))

for row in csv.reader(io.StringIO(buffer.getvalue(), newline="")):
    print(row)


# ---- Listing 8.17 ----
import json
from collections import Counter

from tinykit.data import raw_ticket_export

tickets = []
for number, line in enumerate(raw_ticket_export().splitlines(), start=1):
    try:
        tickets.append(json.loads(line))
    except json.JSONDecodeError as error:
        print(f"line {number}: {error.msg} (column {error.colno})")
print(len(tickets), "tickets parsed")
print("categories:", Counter([t.get("category") for t in tickets]))
print("priority types:", Counter([type(t["priority"]).__name__ for t in tickets]))


# ---- Listing 8.18 ----
TYPES = {"string": str, "integer": int, "number": (int, float),
         "boolean": bool, "array": list, "object": dict}


def check_args(schema, args):
    """Return every problem with args, checked against a small schema."""
    if not isinstance(args, dict):
        return ["arguments must be an object"]
    problems = []
    for name in schema["required"]:
        if name not in args:
            problems.append(f"missing required argument {name!r}")
    for name, value in args.items():
        kind = schema["properties"].get(name)
        if kind is None:
            problems.append(f"unknown argument {name!r}")
        elif (not isinstance(value, TYPES[kind])
              or (isinstance(value, bool) and kind != "boolean")):
            problems.append(f"{name!r} must be of type {kind}")
    return problems


# the arguments of a tool that finds a customer's invoices
LOOKUP_INVOICES = {
    "properties": {"customer_id": "string", "year": "integer",
                   "unpaid_only": "boolean"},
    "required": ["customer_id"],
}
calls = [{"customer_id": "C00042", "year": 2025},
         {"year": 2025},
         {"customer_id": "C00042", "year": "2025"},
         {"customer_id": "C00042", "year": True, "limit": 5},
         ["C00042", 2025]]
for args in calls:
    print(args, "->", check_args(LOOKUP_INVOICES, args) or "ok")


# ---- Listing 8.29 ----
import tempfile
from pathlib import Path

from tinykit.store import atomic_write


def write_rows(file, rows, crash_at):
    """Write rows, one per line, 'crashing' partway through row crash_at."""
    for number, row in enumerate(rows):
        if number == crash_at:
            file.write(row[:4])  # half a line reaches the file
            raise OSError("simulated crash")
        file.write(row + "\n")


def overwrite_in_place(path, rows, crash_at=None):
    with open(path, "w", encoding="utf-8") as file:
        write_rows(file, rows, crash_at)


def replace_atomically(path, rows, crash_at=None):
    with atomic_write(path) as file:
        write_rows(file, rows, crash_at)


old = [f"I{n:06d},{2999 + n}" for n in range(1, 1001)]
new = [f"I{n:06d},{5499 + n}" for n in range(1, 1201)]
for save in (overwrite_in_place, replace_atomically):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "invoices.csv"
        save(path, old)
        try:
            save(path, new, crash_at=700)
        except OSError as error:
            print(f"{save.__name__}: {error}")
        lines = path.read_text(encoding="utf-8").splitlines()
        state = ("old version" if lines == old else "new version" if lines == new
                 else "corrupt: neither version")
        print(f"  {len(lines)} lines, last {lines[-1]!r}: {state}")
        print("  files left:", sorted([p.name for p in Path(folder).iterdir()]))
