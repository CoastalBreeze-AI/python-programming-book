"""A record store: read messy files, report every bad row, write safely (Chapter 8).

Records are plain dicts. A schema is a dict that maps each field name to a
pair (parser, required). A parser takes the raw value from the file and
returns a clean value, or raises ValueError with a message that says what
is wrong. Readers collect every problem as a RowError instead of stopping
at the first one, and writers replace a file only when the new version is
complete.
"""
import contextlib
import csv
import datetime
import hashlib
import io
import json
import os
import re
import tempfile
from pathlib import Path

from tinykit.data import PLANS, REGIONS, TICKET_CATEGORIES


class StoreError(Exception):
    """Base class for the errors this module raises on purpose."""


class SchemaError(StoreError):
    """The file doesn't have the shape the schema needs, such as a column."""


class RowError(StoreError):
    """One field of one row is bad. Its args are (line, field, message)."""


class UnsafePathError(StoreError):
    """A path would lead outside the directory it must stay in."""


def resolve_inside(root, name):
    """Return root / name as an absolute path, if it stays inside root.

    Raises UnsafePathError for names such as '../secret' or '/etc/passwd',
    and for links that point outside root, because resolve() follows them.
    """
    base = Path(root).resolve()
    target = (base / name).resolve()
    if not target.is_relative_to(base):
        raise UnsafePathError(f"{name!r} is outside {base.name!r}")
    return target


# Parsers. Each takes a raw value and returns a clean one or
# raises
# ValueError. Only ValueError means "bad data"; any other
# exception is a
# bug in the parser, and it should stop the program rather than
# be reported.

def _text(value):
    """Return value stripped of surrounding spaces, if it is a string."""
    if not isinstance(value, str):
        raise ValueError(f"expected text, got {type(value).__name__}")
    return value.strip()


_DATE_FORMATS = (
    # 2020-03-10
    (re.compile(r"\d{4}-\d{2}-\d{2}"), "%Y-%m-%d"),
    # 7/5/2022
    (re.compile(r"\d{1,2}/\d{1,2}/\d{4}"), "%m/%d/%Y"),
    # 15 Mar 2021
    (re.compile(r"\d{1,2} [A-Za-z]{3} \d{4}"), "%d %b %Y"),
)


def parse_date(value):
    """Parse a date written as 2020-03-10, 7/5/2022 (month first), or 15 Mar 2021."""
    text = _text(value)
    for pattern, layout in _DATE_FORMATS:
        if pattern.fullmatch(text):
            try:
                return datetime.datetime.strptime(text, layout).date()
            except ValueError:
                raise ValueError(f"no such date: {text!r}") from None
    raise ValueError(f"not a date in a known format: {text!r}")


def parse_datetime(value):
    """Parse an ISO 8601 date and time such as '2020-05-04T05:04:00'."""
    text = _text(value)
    try:
        return datetime.datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(f"not an ISO date and time: {text!r}") from None


_AMOUNT = re.compile(r"\$?(\d+)(?:\.(\d\d))?")


def parse_cents(value):
    """Parse an amount such as '$1,234.50', '94.98', or '12' into int cents.

    A small version of Chapter 2's parse_money, repeated here on purpose so
    that this module depends only on tinykit.data.
    """
    text = _text(value)
    match = _AMOUNT.fullmatch(text.replace(",", ""))
    if match is None:
        raise ValueError(f"not an amount of money: {text!r}")
    dollars, cents = match.groups()
    return int(dollars) * 100 + int(cents or "0")


def parse_name(value):
    """Return a name in 'First Last' order, accepting 'Last, First' too."""
    text = _text(value)
    if "," in text:
        last, first = text.split(",", 1)
        text = f"{first.strip()} {last.strip()}"
    return " ".join(text.split())


_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[a-z]{2,}")


def parse_email(value):
    """Return a lowercased email address, after a basic check of its shape."""
    text = _text(value).lower()
    if not _EMAIL.fullmatch(text):
        raise ValueError(f"not an email address: {text!r}")
    return text


def matching(regex):
    """Return a parser that accepts text matching regex, such as an id."""
    pattern = re.compile(regex)

    def parse(value):
        text = _text(value)
        if not pattern.fullmatch(text):
            raise ValueError(f"{text!r} doesn't match {regex!r}")
        return text
    return parse


def one_of(choices):
    """Return a parser that accepts one of choices, ignoring case and spaces."""
    def parse(value):
        text = _text(value).lower()
        if text not in choices:
            raise ValueError(f"{text!r} is not one of {', '.join(choices)}")
        return text
    return parse


def int_between(low, high):
    """Return a parser for an int from low to high, given as an int or text."""
    def parse(value):
        if isinstance(value, str) and re.fullmatch(r"-?\d+", value.strip()):
            value = int(value)
        # bool is a subclass of int, but True is not a sensible
        # priority.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"not a whole number: {value!r}")
        if not low <= value <= high:
            raise ValueError(f"{value} is not between {low} and {high}")
        return value
    return parse


def parse_hours(value):
    """Accept a JSON number of hours that isn't negative, as a float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"not a number: {value!r}")
    if value < 0:
        raise ValueError(f"negative hours: {value}")
    return float(value)


# Schemas: field name -> (parser, required).

CUSTOMER_SCHEMA = {
    "customer_id": (matching(r"C\d{5}"), True),
    "name": (parse_name, True),
    "email": (parse_email, True),
    "signup_date": (parse_date, True),
    "region": (one_of(REGIONS), True),
    "plan": (one_of(PLANS), True),
    "monthly_charge": (parse_cents, True),
    # adults at the snapshot
    "birth_year": (int_between(1900, 2008), True),
}

# A clean file holds cents, so its column says so. Reading cents
# with
# parse_cents would multiply every charge by 100.
CLEAN_CUSTOMER_SCHEMA = {
    name: spec for name, spec in CUSTOMER_SCHEMA.items() if name != "monthly_charge"
} | {"monthly_cents": (int_between(0, 10**7), True)}

TICKET_SCHEMA = {
    "ticket_id": (matching(r"T\d{5}"), True),
    "customer_id": (matching(r"C\d{5}"), True),
    "opened": (parse_datetime, True),
    "category": (one_of(TICKET_CATEGORIES), True),
    "priority": (int_between(1, 4), True),
    "hours_to_resolve": (parse_hours, False),
    "text": (_text, True),
}


def _is_missing(value):
    return value is None or (isinstance(value, str) and not value.strip())


def validate(raw, schema):
    """Check one dict against a schema. Return (record, problems).

    record holds the parsed value of every schema field that passed, and
    None for optional fields that are missing. problems is a list of
    (field, message) pairs, empty if the dict is valid. Fields that the
    schema doesn't mention are left out of the record.
    """
    record, problems = {}, []
    for name, (parse, required) in schema.items():
        value = raw.get(name)
        if _is_missing(value):
            if required:
                problems.append((name, "missing value"))
            else:
                record[name] = None
            continue
        try:
            record[name] = parse(value)
        except ValueError as error:
            problems.append((name, str(error)))
    return record, problems


# Readers.

@contextlib.contextmanager
def _open_source(source):
    """Yield a text file for a Path, or for a string that holds the text."""
    if isinstance(source, Path):
        with open(source, encoding="utf-8", newline="") as file:
            yield file
    else:
        yield io.StringIO(source)


def _accept(record, line, key, seen, records, errors):
    """Append record unless its key repeats an earlier record's key."""
    if key is not None:
        first = seen.get(record[key])
        if first is not None:
            message = f"duplicate {key} {record[key]!r} (first on line {first})"
            errors.append(RowError(line, key, message))
            return
        seen[record[key]] = line
    records.append(record)


def read_records(source, schema, key=None, fail_fast=False):
    """Read CSV from a Path, or from a string of CSV text. Return (records, errors).

    Every row is checked against schema. Rows with problems are left out of
    records, and each problem becomes a RowError(line, field, message) in
    errors, with line counting the header as line 1. If key names a field,
    a row whose key repeats an earlier row's is reported as a duplicate.
    With fail_fast=True, the first problem is raised instead of collected.
    Raises SchemaError if a required column is absent from the header.
    """
    records, errors, seen = [], [], {}
    with _open_source(source) as file:
        reader = csv.DictReader(file)
        header = reader.fieldnames or []
        absent = [name for name, (_, required) in schema.items()
                  if required and name not in header]
        if absent:
            raise SchemaError(f"missing columns: {', '.join(absent)}")
        for row in reader:
            line = reader.line_num  # physical lines read so far
            if None in row or None in row.values():
                problems = [(None, f"expected {len(header)} fields")]
            else:
                record, problems = validate(row, schema)
            if problems and fail_fast:
                raise RowError(line, *problems[0])
            if problems:
                errors.extend([RowError(line, *p) for p in problems])
            else:
                _accept(record, line, key, seen, records, errors)
    return records, errors


def read_jsonl(source, schema=None, key=None):
    """Read JSON Lines from a Path, or from a string. Return (records, errors).

    Each line must hold one JSON object. Blank lines, invalid JSON, values
    that aren't objects, and (if a schema is given) objects that fail it
    become RowErrors; the other lines become records.
    """
    records, errors, seen = [], [], {}
    with _open_source(source) as file:
        for line, text in enumerate(file, start=1):
            if not text.strip():
                errors.append(RowError(line, None, "blank line"))
                continue
            try:
                value = json.loads(text)
            except json.JSONDecodeError as error:
                errors.append(RowError(line, None, f"invalid JSON: {error.msg}"))
                continue
            if not isinstance(value, dict):
                errors.append(RowError(line, None, "not a JSON object"))
                continue
            problems = []
            if schema is not None:
                value, problems = validate(value, schema)
            if problems:
                errors.extend([RowError(line, *p) for p in problems])
            else:
                _accept(value, line, key, seen, records, errors)
    return records, errors


# Writers. A file is replaced only after its new contents are
# complete and
# on disk, so a crash leaves either the old file or the new one.

def _fsync_directory(directory):
    """Make a rename in directory durable, where the system allows it."""
    # Windows can't open a directory this way.
    if os.name == "posix":
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


@contextlib.contextmanager
def atomic_write(path, newline=None):
    """Yield a text file whose contents replace path only if the block succeeds.

    The data goes to a temporary file in the same directory, which is
    flushed, synced to disk, and then renamed over path with os.replace.
    If the block raises, the temporary file is deleted and path is untouched.
    """
    path = Path(path)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".",
                                suffix=".tmp")
    try:
        with open(fd, "w", encoding="utf-8", newline=newline) as file:
            yield file
            # Python's buffer -> the operating system
            file.flush()
            # the operating system's cache -> the disk
            os.fsync(file.fileno())
        os.replace(temp, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.remove(temp)
        raise
    _fsync_directory(path.parent)


def write_csv_atomic(path, records, fields):
    """Write records (dicts) as CSV with the given columns, atomically.

    Values are written with str(), so dates appear in ISO format. A record
    with a key that isn't in fields raises ValueError, and path is untouched.
    """
    with atomic_write(path, newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def write_json_atomic(path, value):
    """Write value as indented JSON, atomically. Dates become ISO strings."""
    with atomic_write(path, newline="\n") as file:
        json.dump(value, file, indent=2, ensure_ascii=False, default=str)
        file.write("\n")


def file_sha256(path, chunk_size=1 << 16):
    """Return the SHA-256 hash of a file's bytes, as 64 hex digits."""
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        while True:
            # constant memory for any file size
            chunk = file.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def make_manifest(root, names):
    """Return a manifest: one dict per file with its name, size, and hash."""
    entries = []
    for name in names:
        path = resolve_inside(root, name)
        entries.append({"file": name, "bytes": path.stat().st_size,
                        "sha256": file_sha256(path)})
    return entries


def check_manifest(root, manifest):
    """Return a list of problems: files that are missing or have changed."""
    problems = []
    for entry in manifest:
        path = resolve_inside(root, entry["file"])
        if not path.is_file():
            problems.append(f"{entry['file']}: missing")
        elif file_sha256(path) != entry["sha256"]:
            problems.append(f"{entry['file']}: contents changed")
    return problems


# Error reports.

def error_report(errors, source):
    """Turn RowErrors into a list of dicts: source, line, field, message."""
    report = []
    for error in errors:
        line, field, message = error.args
        report.append({"source": source, "line": line,
                       "field": field or "-", "message": message})
    return report


def format_report(report):
    """Return an error report as a text table, one row per problem."""
    if not report:
        return "no problems"
    width = max([len(entry["field"]) for entry in report])
    lines = [f"{'line':>4}  {'field':<{width}}  message"]
    for entry in report:
        lines.append(f"{entry['line']:>4}  {entry['field']:<{width}}  "
                     f"{entry['message']}")
    return "\n".join(lines)
