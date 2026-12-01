"""Tests for tinykit/store.py (Chapter 8).

Every test that touches the disk works in its own temporary directory.
"""
import datetime
import json
import tempfile
import unittest
from pathlib import Path

from tinykit import store
from tinykit.data import raw_customer_export, raw_ticket_export


def problems(errors):
    """Return (line, field) pairs, the part of each RowError tests check."""
    return [error.args[:2] for error in errors]


class TestHierarchy(unittest.TestCase):

    def test_errors_share_a_base(self):
        for kind in (store.SchemaError, store.RowError, store.UnsafePathError):
            self.assertTrue(issubclass(kind, store.StoreError))
        self.assertTrue(issubclass(store.StoreError, Exception))

    def test_row_error_args(self):
        error = store.RowError(6, "region", "missing value")
        self.assertEqual(error.args, (6, "region", "missing value"))


class TestParsers(unittest.TestCase):

    def test_three_date_formats(self):
        expected = datetime.date(2021, 3, 15)
        for text in ("2021-03-15", "3/15/2021", "15 Mar 2021", " 2021-03-15 "):
            self.assertEqual(store.parse_date(text), expected)

    def test_bad_dates(self):
        for text in ("2025-02-30", "13/1/2024", "Mar 15 2021", "", "2021-3-15"):
            with self.assertRaises(ValueError):
                store.parse_date(text)
        with self.assertRaises(ValueError):
            store.parse_date(20210315)

    def test_cents(self):
        self.assertEqual(store.parse_cents("$1,234.50"), 123450)
        self.assertEqual(store.parse_cents("94.98"), 9498)
        self.assertEqual(store.parse_cents("12"), 1200)
        for text in ("n/a", "1.5", "-3.20", "$", "12.345"):
            with self.assertRaises(ValueError):
                store.parse_cents(text)

    def test_name_order(self):
        self.assertEqual(store.parse_name("Nguyen, Ximena"), "Ximena Nguyen")
        self.assertEqual(store.parse_name("  Zoë   Valdez "), "Zoë Valdez")

    def test_one_of_and_int_between(self):
        region = store.one_of(("north", "south"))
        self.assertEqual(region(" NORTH "), "north")
        with self.assertRaises(ValueError):
            region("up")
        priority = store.int_between(1, 4)
        self.assertEqual(priority(3), 3)
        self.assertEqual(priority("3"), 3)
        for bad in (0, 5, "high", True, 2.0, None):
            with self.assertRaises(ValueError):
                priority(bad)

    def test_parsers_reject_wrong_types_with_value_error(self):
        for parse in (store.parse_date, store.parse_cents, store.parse_name,
                      store.parse_email, store.parse_datetime):
            with self.assertRaises(ValueError):
                parse(42)


class TestValidate(unittest.TestCase):

    def test_valid_and_invalid(self):
        schema = {"a": (store.int_between(0, 9), True),
                  "b": (store.parse_name, False)}
        record, found = store.validate({"a": "4", "extra": 1}, schema)
        self.assertEqual(record, {"a": 4, "b": None})
        self.assertEqual(found, [])
        record, found = store.validate({"b": "x"}, schema)
        self.assertEqual(found, [("a", "missing value")])

    def test_collects_every_problem(self):
        schema = {"a": (store.int_between(0, 9), True),
                  "b": (store.int_between(0, 9), True)}
        _, found = store.validate({"a": "10", "b": "x"}, schema)
        self.assertEqual([field for field, _ in found], ["a", "b"])


class TestCustomerExport(unittest.TestCase):

    def setUp(self):
        self.records, self.errors = store.read_records(
            raw_customer_export(), store.CUSTOMER_SCHEMA, key="customer_id")

    def test_every_planted_problem_is_found(self):
        self.assertEqual(problems(self.errors), [
            (6, "monthly_charge"), (10, "region"), (15, "birth_year"),
            (22, "customer_id"), (31, "signup_date")])

    def test_clean_records(self):
        self.assertEqual(len(self.records), 36)
        ids = [r["customer_id"] for r in self.records]
        self.assertEqual(len(ids), len(set(ids)))
        for bad in ("C00005", "C00009", "C00014", "C00029"):
            self.assertNotIn(bad, ids)
        first = self.records[0]
        self.assertEqual(first["signup_date"], datetime.date(2020, 3, 10))
        self.assertEqual(first["monthly_charge"], 9498)
        by_id = {r["customer_id"]: r for r in self.records}
        self.assertEqual(by_id["C00034"]["name"], "Ximena Nguyen")
        self.assertEqual(by_id["C00011"]["region"], "north")
        self.assertEqual(by_id["C00002"]["signup_date"], datetime.date(2021, 3, 15))

    def test_fail_fast(self):
        with self.assertRaises(store.RowError) as caught:
            store.read_records(raw_customer_export(), store.CUSTOMER_SCHEMA,
                               fail_fast=True)
        self.assertEqual(caught.exception.args[:2], (6, "monthly_charge"))

    def test_missing_column(self):
        with self.assertRaises(store.SchemaError):
            store.read_records("customer_id,name\nC00001,Ana\n",
                               store.CUSTOMER_SCHEMA)

    def test_wrong_field_count(self):
        schema = {"a": (store.parse_name, True), "b": (store.parse_name, True)}
        records, errors = store.read_records("a,b\nx,y\nx\nx,y,z\n", schema)
        self.assertEqual(len(records), 1)
        self.assertEqual(problems(errors), [(3, None), (4, None)])

    def test_reads_a_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "customers.csv"
            path.write_text(raw_customer_export(), encoding="utf-8", newline="")
            records, errors = store.read_records(path, store.CUSTOMER_SCHEMA,
                                                 key="customer_id")
        self.assertEqual((len(records), len(errors)), (36, 5))


class TestTicketExport(unittest.TestCase):

    def test_every_planted_problem_is_found(self):
        records, errors = store.read_jsonl(raw_ticket_export(),
                                           store.TICKET_SCHEMA, key="ticket_id")
        self.assertEqual(problems(errors),
                         [(5, None), (12, "category"), (18, "priority"), (24, None)])
        self.assertEqual(len(records), 27)
        self.assertIsInstance(records[0]["opened"], datetime.datetime)

    def test_without_schema(self):
        records, errors = store.read_jsonl('{"a": 1}\n[1, 2]\n{"a": 2}\n')
        self.assertEqual(records, [{"a": 1}, {"a": 2}])
        self.assertEqual(problems(errors), [(2, None)])

    def test_duplicate_key(self):
        records, errors = store.read_jsonl('{"k": 1}\n{"k": 1}\n', key="k")
        self.assertEqual(len(records), 1)
        self.assertEqual(problems(errors), [(2, "k")])


class TestPaths(unittest.TestCase):

    def test_inside_and_outside(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "work"
            root.mkdir()
            (Path(tmp) / "work2").mkdir()
            inside = store.resolve_inside(root, "reports/a.csv")
            self.assertTrue(inside.is_relative_to(root.resolve()))
            for name in ("../secret.txt", "../work2/x", str(Path(tmp) / "x"),
                         "reports/../../x"):
                with self.assertRaises(store.UnsafePathError):
                    store.resolve_inside(root, name)


class TestWriting(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_trip(self):
        records, _ = store.read_records(raw_customer_export(),
                                        store.CUSTOMER_SCHEMA, key="customer_id")
        for record in records:
            record["monthly_cents"] = record.pop("monthly_charge")
        path = self.root / "clean.csv"
        store.write_csv_atomic(path, records, list(store.CLEAN_CUSTOMER_SCHEMA))
        again, errors = store.read_records(path, store.CLEAN_CUSTOMER_SCHEMA)
        self.assertEqual(errors, [])
        self.assertEqual(again, records)
        self.assertEqual(again[0]["monthly_cents"], 9498)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["clean.csv"])

    def test_failed_write_keeps_old_file(self):
        path = self.root / "out.csv"
        path.write_text("old\n", encoding="utf-8")
        with self.assertRaises(ValueError):  # a key not in fields
            store.write_csv_atomic(path, [{"a": 1}, {"b": 2}], ["a"])
        self.assertEqual(path.read_text(encoding="utf-8"), "old\n")
        self.assertEqual([p.name for p in self.root.iterdir()], ["out.csv"])

    def test_atomic_write_on_exception(self):
        path = self.root / "notes.txt"
        with self.assertRaises(RuntimeError):
            with store.atomic_write(path) as file:
                file.write("half")
                raise RuntimeError("crash")
        self.assertFalse(path.exists())
        self.assertEqual(list(self.root.iterdir()), [])

    def test_json_atomic(self):
        path = self.root / "r.json"
        store.write_json_atomic(path, {"day": datetime.date(2025, 1, 2), "n": "Zoë"})
        text = path.read_text(encoding="utf-8")
        self.assertEqual(json.loads(text), {"day": "2025-01-02", "n": "Zoë"})
        self.assertIn("Zoë", text)

    def test_sha256_and_manifest(self):
        path = self.root / "a.txt"
        path.write_bytes(b"abc")
        self.assertEqual(
            store.file_sha256(path),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        big = self.root / "big.bin"
        big.write_bytes(b"x" * 200_000)
        self.assertEqual(store.file_sha256(big), store.file_sha256(big, chunk_size=7))
        manifest = store.make_manifest(self.root, ["a.txt", "big.bin"])
        self.assertEqual(manifest[0]["bytes"], 3)
        self.assertEqual(store.check_manifest(self.root, manifest), [])
        path.write_bytes(b"abd")
        big.unlink()
        self.assertEqual(store.check_manifest(self.root, manifest),
                         ["a.txt: contents changed", "big.bin: missing"])


class TestReport(unittest.TestCase):

    def test_report_and_table(self):
        errors = [store.RowError(6, "region", "missing value"),
                  store.RowError(24, None, "blank line")]
        report = store.error_report(errors, "x.csv")
        self.assertEqual(report[1], {"source": "x.csv", "line": 24, "field": "-",
                                     "message": "blank line"})
        table = store.format_report(report).splitlines()
        self.assertEqual(len(table), 3)
        self.assertTrue(table[1].startswith("   6  region"))
        self.assertEqual(store.format_report([]), "no problems")


if __name__ == "__main__":
    unittest.main()
