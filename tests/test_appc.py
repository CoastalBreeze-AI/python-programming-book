"""Tests for the company simulator, tinykit/data.py (Appendix C)."""
import datetime as dt
import hashlib
import itertools
import json
import os
import unittest

from tinykit import data
from tinykit.data import END, _add_months, make_company

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PY = os.path.join(HERE, "..", "tinykit", "data.py")
SHA256 = "a6a74ecbcaa6fcb0944840e95d83a2d4a2d94347248f85fe85f55ee6a0ec5784"


class TestCompany(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.company = make_company()

    def test_counts(self):
        sizes = {k: len(v) for k, v in self.company.items()}
        self.assertEqual(sizes, {"customers": 2000, "subscriptions": 2000,
                                 "invoices": 30060, "tickets": 8073})

    def test_ids_unique_and_ordered(self):
        for name, key in [("customers", "customer_id"), ("invoices", "invoice_id"),
                          ("tickets", "ticket_id")]:
            ids = [r[key] for r in self.company[name]]
            self.assertEqual(ids, sorted(set(ids)))

    def test_emails_unique(self):
        emails = [c["email"] for c in self.company["customers"]]
        self.assertEqual(len(emails), len(set(emails)))

    def test_money_is_int_cents(self):
        for inv in self.company["invoices"]:
            self.assertIsInstance(inv["amount_cents"], int)

    def test_invoice_rule_exact(self):
        expected = set()
        for sub in self.company["subscriptions"]:
            start, end = sub["start_date"], sub["end_date"]
            billing = start.replace(day=min(start.day, 28))
            k = 1
            while _add_months(start, k) <= END:
                if end is None or _add_months(start, k) < end:
                    expected.add((sub["customer_id"], _add_months(billing, k)))
                k += 1
        actual = {(i["customer_id"], i["invoice_date"])
                  for i in self.company["invoices"]}
        self.assertEqual(expected, actual)

    def test_invoices_before_end_date(self):
        ends = {s["customer_id"]: s["end_date"] for s in self.company["subscriptions"]}
        for inv in self.company["invoices"]:
            end = ends[inv["customer_id"]]
            self.assertTrue(end is None or inv["invoice_date"] < end)

    def test_tickets_in_time_order(self):
        times = [t["opened"] for t in self.company["tickets"]]
        self.assertEqual(times, sorted(times))
        self.assertLessEqual(times[-1].date(), END)

    def test_referrers_signed_up_earlier(self):
        for referrer, referred in data.referral_edges(self.company):
            self.assertLess(referrer, referred)
        self.assertEqual(len(data.referral_edges(self.company)), 386)

    def test_reproducible(self):
        self.assertEqual(make_company(seed=3, n_customers=50),
                         make_company(seed=3, n_customers=50))


class TestOtherGenerators(unittest.TestCase):
    def test_customer_export_planted_problems(self):
        lines = data.raw_customer_export().splitlines()
        self.assertEqual(len(lines), 42)
        self.assertIn(",n/a,", lines[5])
        self.assertEqual(lines[9].split(",")[4], "")
        self.assertTrue(lines[14].endswith(",1890"))
        self.assertEqual(lines[20], lines[21])
        self.assertIn("2025-02-30", lines[30])

    def test_ticket_export_planted_problems(self):
        lines = data.raw_ticket_export().splitlines()
        self.assertEqual(len(lines), 31)
        with self.assertRaises(json.JSONDecodeError):
            json.loads(lines[4])
        self.assertNotIn("category", json.loads(lines[11]))
        self.assertEqual(json.loads(lines[17])["priority"], "high")
        self.assertEqual(lines[23], "")

    def test_stream_is_lazy_and_ordered(self):
        events = list(itertools.islice(data.stream_events(), 1000))
        self.assertEqual([e["time"] for e in events],
                         sorted(e["time"] for e in events))
        self.assertEqual(events[0]["action"], "play")

    def test_network_and_catalog(self):
        nodes, edges = data.make_network()
        self.assertEqual((len(nodes), len(edges)), (13, 19))
        self.assertEqual(edges[0], ("ORIGIN", "IAD", 5))
        titles = data.make_catalog()
        self.assertEqual(len({t["title"] for t in titles}), 300)

    def test_hash_matches_appendix_c(self):
        with open(DATA_PY, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), SHA256)


if __name__ == "__main__":
    unittest.main()
