"""Tests for tinykit.money (Chapter 2).

Run it from the folder that contains tests/ and tinykit/:
    python -m unittest tests.test_ch02
"""
import unittest
from decimal import Decimal

from tinykit.data import make_company
from tinykit.money import (add_tax, apply_rate, format_money, parse_money,
                           split_cents)


class ParseMoneyTest(unittest.TestCase):
    def test_accepted_forms(self):
        cases = {
            "$1,234.50": 123450,
            "12": 1200,
            "0.5": 50,
            "-3.20": -320,
            "-$3.20": -320,
            "  $7.05 ": 705,
            "1234567.89": 123456789,
            "$1,234,567": 123456700,
            "0": 0,
            "007": 700,
            "0.05": 5,
        }
        for text, cents in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_money(text), cents)

    def test_rejected_forms(self):
        bad = ["", "$", "-", "abc", "1.234", "12.", ".5", "1,23", "12,34.00",
               "1e3", "NaN", "inf", "+5", "--3", "$-3", "3.2.1", "1 000",
               "١٢", "²", "(3.20)", "12.3x", "$$5"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_money(text)

    def test_result_is_int(self):
        self.assertIs(type(parse_money("$19.99")), int)


class FormatMoneyTest(unittest.TestCase):
    def test_examples(self):
        cases = {123450: "$1,234.50", -320: "-$3.20", 0: "$0.00", 5: "$0.05",
                 100: "$1.00", 99: "$0.99", -5: "-$0.05",
                 162859785: "$1,628,597.85"}
        for cents, text in cases.items():
            with self.subTest(cents=cents):
                self.assertEqual(format_money(cents), text)

    def test_rejects_float(self):
        with self.assertRaises(TypeError):
            format_money(19.99)

    def test_round_trip(self):
        for cents in [0, 1, 9, 10, 99, 100, 101, 99999, 100000, 123456789,
                      -1, -99, -100, -123456789]:
            with self.subTest(cents=cents):
                self.assertEqual(parse_money(format_money(cents)), cents)


class RateTest(unittest.TestCase):
    def test_apply_rate_rounds_half_up(self):
        self.assertEqual(apply_rate(200, "0.0825"), 17)    # 16.5 -> 17
        self.assertEqual(apply_rate(1000, "0.0825"), 83)   # 82.5 -> 83
        self.assertEqual(apply_rate(5, "0.5"), 3)          # 2.5 -> 3
        self.assertEqual(apply_rate(-5, "0.5"), -3)        # away from zero
        self.assertEqual(apply_rate(2999, "0.0825"), 247)  # 247.4175

    def test_apply_rate_other_types(self):
        self.assertEqual(apply_rate(2999, 2), 5998)
        self.assertEqual(apply_rate(2999, Decimal("0.5")), 1500)
        self.assertIs(type(apply_rate(2999, "0.1")), int)

    def test_apply_rate_refuses_float(self):
        with self.assertRaises(TypeError):
            apply_rate(2999, 0.0825)

    def test_add_tax(self):
        self.assertEqual(add_tax(2999, "0.0825"), 3246)
        self.assertEqual(add_tax(0, "0.0825"), 0)


class SplitCentsTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(split_cents(1000, 3), [334, 333, 333])
        self.assertEqual(split_cents(7999, 4), [2000, 2000, 2000, 1999])
        self.assertEqual(split_cents(6, 3), [2, 2, 2])
        self.assertEqual(split_cents(2, 5), [1, 1, 0, 0, 0])
        self.assertEqual(split_cents(5, 1), [5])

    def test_parts_add_up_and_differ_by_at_most_one(self):
        for total in [0, 1, 99, 100, 7999, 123457, -1000]:
            for n in range(1, 12):
                with self.subTest(total=total, n=n):
                    parts = split_cents(total, n)
                    self.assertEqual(len(parts), n)
                    self.assertEqual(sum(parts), total)
                    self.assertLessEqual(max(parts) - min(parts), 1)

    def test_rejects_bad_n(self):
        for n in [0, -3]:
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    split_cents(100, n)


class CompanyTest(unittest.TestCase):
    def test_2025_revenue(self):
        company = make_company()
        total = sum(inv["amount_cents"] for inv in company["invoices"]
                    if inv["invoice_date"].year == 2025)
        self.assertEqual(total, 57062189)
        self.assertEqual(format_money(total), "$570,621.89")


if __name__ == "__main__":
    unittest.main()
