"""Chapter 15 demonstration: Listing 15.2.

Generated from the chapter, so it matches the printed code.
It tests cents.py, beside it.
Run it from demos/separate/:
    python -m unittest -v test_cents
"""


# ---- Listing 15.2 ----
import unittest

from cents import mean_dollars, split_cents


class TestSplitCents(unittest.TestCase):
    def setUp(self):
        # The three plan prices, in cents. setUp runs before
        # every test.
        self.prices = [2999, 5499, 7999]

    def test_even_split(self):
        self.assertEqual(split_cents(900, 3), [300, 300, 300])

    def test_remainder_goes_to_first_shares(self):
        self.assertEqual(split_cents(1001, 3), [334, 334, 333])

    def test_shares_add_up(self):
        for total in self.prices:
            for parts in [1, 2, 3, 7]:
                with self.subTest(total=total, parts=parts):
                    shares = split_cents(total, parts)
                    self.assertEqual(sum(shares), total)
                    self.assertLessEqual(max(shares) - min(shares), 1)

    def test_one_part(self):
        self.assertIn(2999, split_cents(2999, 1))

    def test_rejects_zero_parts(self):
        with self.assertRaises(ValueError) as caught:
            split_cents(100, 0)
        self.assertIn("at least 1", str(caught.exception))


class TestMeanDollars(unittest.TestCase):
    def test_mean_of_prices(self):
        self.assertAlmostEqual(mean_dollars([2999, 5499, 7999]), 54.99)

    def test_tenths_do_not_add_exactly(self):
        # 0.1 + 0.2
        total = mean_dollars([10]) + mean_dollars([20])
        self.assertNotEqual(total, 0.3)
        self.assertAlmostEqual(total, 0.3)


if __name__ == "__main__":
    unittest.main()
