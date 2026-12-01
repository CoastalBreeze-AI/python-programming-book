"""Tests for tinykit/algos.py (Chapter 12)."""
import bisect
import math
import random
import unittest

from tinykit import algos
from tinykit.data import make_company

SORTS = [algos.insertion_sort, algos.merge_sort, algos.quicksort]


class TestSearching(unittest.TestCase):

    def test_linear_search(self):
        items = [5, 3, 8, 3]
        self.assertEqual(algos.linear_search(items, 3), 1)
        self.assertEqual(algos.linear_search(items, 7), -1)
        self.assertEqual(algos.linear_search([], 7), -1)
        tally = [0]
        algos.linear_search(items, 8, tally=tally)
        self.assertEqual(tally[0], 3)

    def test_binary_search_matches_bisect_left(self):
        rng = random.Random(1)
        for n in range(0, 40):
            items = sorted(rng.randrange(10) for _ in range(n))
            for target in range(-1, 12):
                self.assertEqual(algos.binary_search(items, target),
                                 bisect.bisect_left(items, target))

    def test_binary_search_with_key(self):
        rows = [{"id": i, "v": v} for i, v in enumerate([1, 4, 4, 9])]
        self.assertEqual(algos.binary_search(rows, 4, key=lambda r: r["v"]), 1)
        self.assertEqual(algos.binary_search(rows, 10, key=lambda r: r["v"]), 4)

    def test_binary_search_comparisons_are_logarithmic(self):
        items = list(range(1_000_000))
        tally = [0]
        algos.binary_search(items, 123_456, tally=tally)
        self.assertLessEqual(tally[0], math.ceil(math.log2(len(items) + 1)))


class TestSorting(unittest.TestCase):

    def test_sorts_agree_with_sorted(self):
        rng = random.Random(2)
        cases = [[], [1], [2, 1], [3, 3, 3], list(range(50)),
                 list(range(50, 0, -1))]
        cases += [[rng.randrange(20) for _ in range(rng.randrange(60))]
                  for _ in range(30)]
        for sort in SORTS:
            for case in cases:
                with self.subTest(sort=sort.__name__, case=case):
                    self.assertEqual(sort(case), sorted(case))

    def test_input_unchanged(self):
        data = [3, 1, 2]
        for sort in SORTS:
            sort(data)
            self.assertEqual(data, [3, 1, 2])

    def test_key_and_reverse_style_key(self):
        words = ["pear", "Fig", "apple", "kiwi"]
        for sort in SORTS:
            self.assertEqual(sort(words, key=str.lower),
                             sorted(words, key=str.lower))
            self.assertEqual(sort([3, 1, 2], key=lambda x: -x), [3, 2, 1])

    def test_stability(self):
        rng = random.Random(3)
        records = [(rng.randrange(5), i) for i in range(200)]
        for sort in [algos.insertion_sort, algos.merge_sort]:
            result = sort(records, key=lambda r: r[0])
            self.assertEqual(result, sorted(records, key=lambda r: r[0]))

    def test_comparison_counts(self):
        n = 256
        tally = [0]
        algos.insertion_sort(list(range(n)), tally=tally)
        self.assertEqual(tally[0], n - 1)
        tally = [0]
        algos.insertion_sort(list(range(n, 0, -1)), tally=tally)
        self.assertEqual(tally[0], n * (n - 1) // 2)
        tally = [0]
        algos.merge_sort(random.Random(4).sample(range(n), n), tally=tally)
        self.assertLessEqual(tally[0], n * math.log2(n) - n + 1)
        self.assertGreaterEqual(tally[0], math.ceil(math.log2(math.factorial(n))))

    def test_quicksort_is_deterministic_given_seed(self):
        data = random.Random(5).sample(range(1000), 1000)
        t1, t2 = [0], [0]
        algos.quicksort(data, tally=t1, seed=7)
        algos.quicksort(data, tally=t2, seed=7)
        self.assertEqual(t1, t2)

    def test_quicksort_handles_sorted_and_repeated_input(self):
        tally = [0]
        algos.quicksort(list(range(5000)), tally=tally)
        self.assertLess(tally[0], 5000 * 40)
        tally = [0]
        result = algos.quicksort([1, 2, 3] * 2000, tally=tally)
        self.assertEqual(result, sorted([1, 2, 3] * 2000))
        self.assertLess(tally[0], 6000 * 4)

    def test_deep_input_does_not_hit_recursion_limit(self):
        data = list(range(20_000))
        self.assertEqual(algos.quicksort(data), data)
        self.assertEqual(algos.merge_sort(data), data)

    def test_is_sorted(self):
        self.assertTrue(algos.is_sorted([]))
        self.assertTrue(algos.is_sorted([1, 1, 2]))
        self.assertFalse(algos.is_sorted([2, 1]))
        self.assertTrue(algos.is_sorted([3, 2, 1], key=lambda x: -x))
        self.assertTrue(algos.is_sorted(iter([1, 2, 3])))


class TestEditDistance(unittest.TestCase):

    def test_known_values(self):
        self.assertEqual(algos.edit_distance("kitten", "sitting"), 3)
        self.assertEqual(algos.edit_distance("", "abc"), 3)
        self.assertEqual(algos.edit_distance("abc", ""), 3)
        self.assertEqual(algos.edit_distance("same", "same"), 0)
        self.assertEqual(algos.edit_distance("flaw", "lawn"), 2)

    def test_symmetric_and_matches_table(self):
        rng = random.Random(6)
        for _ in range(50):
            a = "".join(rng.choice("abc") for _ in range(rng.randrange(8)))
            b = "".join(rng.choice("abc") for _ in range(rng.randrange(8)))
            d = algos.edit_distance(a, b)
            self.assertEqual(d, algos.edit_distance(b, a))
            self.assertEqual(d, algos.edit_table(a, b)[-1][-1])

    def test_alignment_rebuilds_target_at_cost(self):
        rng = random.Random(7)
        for _ in range(50):
            a = "".join(rng.choice("abcd") for _ in range(rng.randrange(9)))
            b = "".join(rng.choice("abcd") for _ in range(rng.randrange(9)))
            edits = algos.alignment(a, b)
            self.assertEqual("".join(x for _, x, _ in edits), a)
            self.assertEqual("".join(y for _, _, y in edits), b)
            cost = sum(op != "keep" for op, _, _ in edits)
            self.assertEqual(cost, algos.edit_distance(a, b))

    def test_closest(self):
        names = ["Ana Diaz", "Ann Diaz", "Bob Stone", "ana diaz"]
        result = algos.closest("Ana Diza", names, k=2)
        self.assertEqual(result[0][0], 2)
        self.assertEqual(len(result), 2)
        result = algos.closest("BOB STONE", names, k=1)
        self.assertEqual(result, [(0, "Bob Stone")])

    def test_closest_on_company_names(self):
        names = [c["name"] for c in make_company()["customers"][:200]]
        target = names[10]
        typo = target[:2] + target[3] + target[2] + target[4:]
        best = algos.closest(typo, names, k=1)[0]
        self.assertLessEqual(best[0], 2)


if __name__ == "__main__":
    unittest.main()
