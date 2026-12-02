"""Chapter 8 lab: Listings 8.25, 8.27, 8.28.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch08_record_store_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 8.25 ----
from tinykit.data import raw_customer_export
from tinykit.store import CUSTOMER_SCHEMA, error_report, format_report, read_records

records, errors = read_records(raw_customer_export(), CUSTOMER_SCHEMA,
                               key="customer_id")
print(f"{len(records)} clean records, {len(errors)} problems")
print(format_report(error_report(errors, "customers.csv")))

by_id = {record["customer_id"]: record for record in records}
for customer_id in ("C00002", "C00011", "C00034"):
    print(by_id[customer_id])


# ---- Listing 8.27 ----
from tinykit.data import raw_ticket_export
from tinykit.store import TICKET_SCHEMA, error_report, format_report, read_jsonl

tickets, errors = read_jsonl(raw_ticket_export(), TICKET_SCHEMA, key="ticket_id")
print(f"{len(tickets)} clean tickets, {len(errors)} problems")
print(format_report(error_report(errors, "tickets.jsonl")))
print(tickets[0]["opened"], type(tickets[0]["opened"]).__name__,
      tickets[0]["priority"], type(tickets[0]["priority"]).__name__)


# ---- Listing 8.28 ----
import tempfile
from pathlib import Path

from tinykit.data import raw_customer_export, raw_ticket_export
from tinykit.store import (CLEAN_CUSTOMER_SCHEMA, CUSTOMER_SCHEMA, TICKET_SCHEMA,
                           check_manifest, error_report, make_manifest, read_jsonl,
                           read_records, resolve_inside, write_csv_atomic,
                           write_json_atomic)


def to_clean(record):
    """Rename monthly_charge, which now holds cents, to monthly_cents."""
    clean = dict(record)
    clean["monthly_cents"] = clean.pop("monthly_charge")
    return clean


customers, customer_errors = read_records(raw_customer_export(), CUSTOMER_SCHEMA,
                                          key="customer_id")
customers = [to_clean(record) for record in customers]
tickets, ticket_errors = read_jsonl(raw_ticket_export(), TICKET_SCHEMA,
                                    key="ticket_id")
report = (error_report(customer_errors, "customers.csv")
          + error_report(ticket_errors, "tickets.jsonl"))

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    resolve_inside(root, "clean").mkdir()
    write_csv_atomic(resolve_inside(root, "clean/customers.csv"), customers,
                     list(CLEAN_CUSTOMER_SCHEMA))
    write_json_atomic(resolve_inside(root, "clean/problems.json"), report)

    names = ["clean/customers.csv", "clean/problems.json"]
    manifest = make_manifest(root, names)
    write_json_atomic(resolve_inside(root, "MANIFEST.json"), manifest)
    for entry in manifest:
        print(f"{entry['file']:<20} {entry['bytes']:>5} bytes  {entry['sha256'][:16]}")
    print("files:", sorted([p.name for p in (root / "clean").iterdir()]))
    print("check:", check_manifest(root, manifest) or "all files match")

    path = resolve_inside(root, "clean/customers.csv")
    again, errors = read_records(path, CLEAN_CUSTOMER_SCHEMA, key="customer_id")
    print("round trip equal:", again == customers, "| problems:", len(errors))

    with open(path, "a", encoding="utf-8", newline="") as file:
        file.write("C00099,Late Addition,late@example.com,2025-12-31,east,basic,"
                   "1990,2999\r\n")
    print("check:", check_manifest(root, manifest))
