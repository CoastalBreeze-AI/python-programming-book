"""Tests for tinykit.seq (Chapter 5)."""
import copy
import unittest

from tinykit.data import make_company
from tinykit.seq import (chunks, dedupe, dedupe_sorted, monthly_revenue,
                         moving_average, random_ints, running_total, sum_by_key,
                         time_growth, time_it, top_k)


class TestRunningTotalAndAverage(unittest.TestCase):
    def test_running_total(self):
        self.assertEqual(running_total([3, 1, 4, 1, 5]), [3, 4, 8, 9, 14])
        self.assertEqual(running_total([]), [])

    def test_moving_average_matches_direct_means(self):
        values = random_ints(50, 1000, seed=3)
        for k in [1, 2, 7, 50]:
            direct = [sum(values[i:i + k]) / k for i in range(len(values) - k + 1)]
            got = moving_average(values, k)
            self.assertEqual(len(got), len(values) - k + 1)
            for a, b in zip(got, direct):
                self.assertAlmostEqual(a, b)

    def test_moving_average_rejects_bad_window(self):
        with self.assertRaises(ValueError):
            moving_average([1, 2, 3], 0)
        with self.assertRaises(ValueError):
            moving_average([1, 2, 3], 4)


class TestChunksAndDedupe(unittest.TestCase):
    def test_chunks(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])
        self.assertEqual(chunks((1, 2), 5), [[1, 2]])
        self.assertEqual(chunks([], 3), [])
        with self.assertRaises(ValueError):
            chunks([1], 0)

    def test_chunks_are_new_lists(self):
        items = [1, 2, 3]
        parts = chunks(items, 3)
        parts[0].append(4)
        self.assertEqual(items, [1, 2, 3])

    def test_dedupe_keeps_first_occurrences_in_order(self):
        self.assertEqual(dedupe([3, 1, 3, 2, 1]), [3, 1, 2])
        self.assertEqual(dedupe_sorted([3, 1, 3, 2, 1]), [3, 1, 2])
        self.assertEqual(dedupe([]), [])
        self.assertEqual(dedupe_sorted([]), [])

    def test_two_dedupes_agree(self):
        for seed in range(5):
            items = random_ints(300, 40, seed=seed)
            self.assertEqual(dedupe(items), dedupe_sorted(items))
            self.assertEqual(dedupe(items), list(dict.fromkeys(items)))

    def test_dedupe_does_not_change_input(self):
        items = [2, 2, 1]
        before = copy.copy(items)
        dedupe(items)
        dedupe_sorted(items)
        self.assertEqual(items, before)


class TestTopKAndGrouping(unittest.TestCase):
    def test_top_k_is_stable(self):
        rows = [("a", 5), ("b", 9), ("c", 5), ("d", 1), ("e", 9)]
        got = top_k(rows, 3, key=lambda row: row[1])
        self.assertEqual(got, [("b", 9), ("e", 9), ("a", 5)])
        self.assertEqual(top_k([1, 2], 5), [2, 1])
        self.assertEqual(top_k([1, 2], 0), [])
        with self.assertRaises(ValueError):
            top_k([1], -1)

    def test_sum_by_key(self):
        pairs = [("b", 2), ("a", 1), ("b", 3)]
        self.assertEqual(sum_by_key(pairs), [("a", 1), ("b", 5)])
        self.assertEqual(sum_by_key([]), [])

    def test_monthly_revenue_on_company(self):
        invoices = make_company()["invoices"]
        months = monthly_revenue(invoices)
        self.assertEqual(len(months), 71)
        self.assertEqual(months[0][:2], (2020, 2))
        self.assertEqual(months[-1][:2], (2025, 12))
        self.assertEqual(months, sorted(months))
        self.assertEqual(sum(cents for _, _, cents in months), 162_859_785)
        by_2025 = sum(cents for year, _, cents in months if year == 2025)
        self.assertEqual(by_2025, 57_062_189)


class TestTiming(unittest.TestCase):
    def test_time_it_returns_a_small_positive_number(self):
        seconds = time_it(sum, [1, 2, 3], repeat=3)
        self.assertGreaterEqual(seconds, 0.0)
        self.assertLess(seconds, 1.0)

    def test_time_growth_rows(self):
        rows = time_growth(sorted, [100, 200], repeat=1)
        self.assertEqual([row[0] for row in rows], [100, 200])
        self.assertIsNone(rows[0][2])
        self.assertGreater(rows[1][2], 0.0)

    def test_random_ints_is_reproducible(self):
        self.assertEqual(random_ints(10, 5, seed=1), random_ints(10, 5, seed=1))
        self.assertTrue(all(0 <= x < 5 for x in random_ints(100, 5)))


if __name__ == "__main__":
    unittest.main()
