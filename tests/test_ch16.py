"""Tests for tinykit/parallel.py (Chapter 16).

Run it from the folder that contains tests/ and tinykit/:
    python -m unittest tests.test_ch16
"""
import asyncio
import unittest
import urllib.error

from tinykit.data import make_company
from tinykit.parallel import (amdahl_speedup, chunked, close_pairs, edit_distance,
                              fetch_async, fetch_customer, fetch_serial,
                              fetch_threaded, fit_serial_fraction, gustafson_speedup,
                              map_with, measure, name_pairs, profile_call,
                              revenue_by_region, revenue_by_region_slow,
                              running_service, time_pool)


class TestMeasuring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.company = make_company()
        cls.small = make_company(seed=1, n_customers=200)

    def test_measure_returns_repeat_times(self):
        times = measure(sum, range(1000), repeat=4, warmup=2)
        self.assertEqual(len(times), 4)
        self.assertTrue(all(t >= 0 for t in times))

    def test_reports_agree_and_match_the_data(self):
        fast = revenue_by_region(self.company, 2025)
        self.assertEqual(sum(fast.values()), 57_062_189)  # Appendix C
        self.assertEqual(list(fast), sorted(fast))
        for year in [2021, 2024]:
            self.assertEqual(revenue_by_region_slow(self.small, year),
                             revenue_by_region(self.small, year))

    def test_profile_points_at_the_search(self):
        result, rows = profile_call(revenue_by_region_slow, self.small, 2024, top=3)
        self.assertEqual(result, revenue_by_region(self.small, 2024))
        self.assertEqual(len(rows), 3)
        name, calls, share = rows[0]
        self.assertEqual(name, "region_of")
        n_invoices = sum(i["invoice_date"].year == 2024 for i in self.small["invoices"])
        self.assertEqual(int(calls), n_invoices)
        self.assertGreater(share, 0.5)

    def test_unknown_customer_raises(self):
        from tinykit.parallel import region_of
        with self.assertRaises(KeyError):
            region_of(self.small["customers"], "C99999")


class TestCpuWork(unittest.TestCase):
    def test_edit_distance(self):
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(edit_distance("", "abc"), 3)
        self.assertEqual(edit_distance("Zoë", "Zoe"), 1)
        self.assertEqual(edit_distance("same", "same"), 0)

    def test_name_pairs_are_reproducible(self):
        company = make_company(n_customers=50)
        self.assertEqual(name_pairs(company, 20, seed=3),
                         name_pairs(company, 20, seed=3))
        self.assertEqual(len(name_pairs(company, 20)), 20)

    def test_chunked(self):
        self.assertEqual(chunked(list(range(7)), 3), [[0, 1, 2], [3, 4, 5], [6]])
        self.assertEqual(chunked([], 3), [])

    def test_pools_agree_with_serial(self):
        pairs = name_pairs(make_company(n_customers=100), 400)
        chunks = chunked(pairs, 100)
        expected = [close_pairs(chunk) for chunk in chunks]
        self.assertEqual(map_with("serial", close_pairs, chunks), expected)
        self.assertEqual(map_with("threads", close_pairs, chunks, workers=3), expected)
        # One worker keeps this quick; it still tests pickling and spawn.
        self.assertEqual(map_with("processes", close_pairs, chunks, workers=1),
                         expected)

    def test_bad_kind(self):
        with self.assertRaises(ValueError):
            map_with("fibers", len, [[1]])

    def test_time_pool(self):
        startup, times = time_pool("threads", len, [[1, 2], [3]], workers=2, repeat=2)
        self.assertEqual(len(times), 2)
        self.assertGreater(startup, -0.05)


class TestService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.company = make_company(n_customers=30)
        cls.ids = [c["customer_id"] for c in cls.company["customers"][:12]]

    def test_fetch_one_and_404(self):
        with running_service(self.company, delay=0.0) as url:
            self.assertTrue(url.startswith("http://127.0.0.1:"))
            row = fetch_customer(url, "C00001")
            self.assertEqual(row["customer_id"], "C00001")
            self.assertEqual(set(row), {"customer_id", "name", "region", "plan"})
            with self.assertRaises(urllib.error.HTTPError) as caught:
                fetch_customer(url, "C99999")
            self.assertEqual(caught.exception.code, 404)
            caught.exception.close()

    def test_clients_agree_and_keep_order(self):
        with running_service(self.company, delay=0.01) as url:
            serial = fetch_serial(url, self.ids)
            self.assertEqual([r["customer_id"] for r in serial], self.ids)
            self.assertEqual(fetch_threaded(url, self.ids, workers=4), serial)
            self.assertEqual(asyncio.run(fetch_async(url, self.ids, limit=4)), serial)

    def test_async_error_cancels_the_group(self):
        with running_service(self.company, delay=0.0) as url:
            with self.assertRaises(ExceptionGroup) as caught:
                asyncio.run(fetch_async(url, ["C00001", "C99999"], limit=2))
            errors = caught.exception.exceptions
            self.assertTrue(any(isinstance(e, urllib.error.HTTPError) for e in errors))
            for error in errors:
                error.close()

    def test_server_stops(self):
        with running_service(self.company, delay=0.0) as url:
            pass
        with self.assertRaises(urllib.error.URLError):
            fetch_customer(url, "C00001", timeout=2)


class TestSpeedupLaws(unittest.TestCase):
    def test_amdahl_and_gustafson(self):
        self.assertAlmostEqual(amdahl_speedup(0.1, 10), 1 / 0.19)
        self.assertAlmostEqual(amdahl_speedup(0.0, 8), 8.0)
        self.assertAlmostEqual(amdahl_speedup(1.0, 8), 1.0)
        self.assertAlmostEqual(gustafson_speedup(0.1, 10), 9.1)

    def test_fit_recovers_serial_fraction(self):
        times = {p: 10.0 * (0.2 + 0.8 / p) for p in [1, 2, 4, 8]}
        self.assertAlmostEqual(fit_serial_fraction(times), 0.2)

    def test_fit_needs_one_worker_and_more(self):
        with self.assertRaises(ValueError):
            fit_serial_fraction({2: 1.0, 4: 0.6})
        with self.assertRaises(ValueError):
            fit_serial_fraction({1: 1.0})


if __name__ == "__main__":
    unittest.main()
