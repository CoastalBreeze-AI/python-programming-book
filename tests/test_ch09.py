"""Tests for Chapter 9: tinykit.model and tinykit.hashmap."""
import dataclasses
import datetime
import unittest

from tinykit.data import make_company
from tinykit.hashmap import HashMap
from tinykit.model import Company, Customer, Invoice, Money, Subscription

D = datetime.date


class MoneyTest(unittest.TestCase):
    def test_parse_and_str(self):
        self.assertEqual(Money.parse("$1,234.50"), Money(123450))
        self.assertEqual(Money.parse("12"), Money(1200))
        self.assertEqual(Money.parse("0.5"), Money(50))
        self.assertEqual(Money.parse("-3.20"), Money(-320))
        self.assertEqual(str(Money(123450)), "$1,234.50")
        self.assertEqual(str(Money(-320)), "-$3.20")
        self.assertEqual(str(Money(5, "EUR")), "0.05 EUR")
        for bad in ["", "abc", "1.234", "1,23", "$$1"]:
            with self.assertRaises(ValueError):
                Money.parse(bad)

    def test_arithmetic(self):
        a, b = Money(250), Money(100)
        self.assertEqual(a + b, Money(350))
        self.assertEqual(a - b, Money(150))
        self.assertEqual(-a, Money(-250))
        self.assertEqual(a * 3, Money(750))
        self.assertEqual(3 * a, Money(750))
        self.assertEqual(sum([a, b]), Money(350))
        self.assertEqual(sum([a, b], start=Money(0)), Money(350))
        self.assertFalse(Money(0))
        self.assertTrue(a)

    def test_refuses_bad_operands(self):
        with self.assertRaises(ValueError):
            Money(1) + Money(1, "EUR")
        with self.assertRaises(ValueError):
            Money(1) < Money(1, "EUR")
        with self.assertRaises(TypeError):
            Money(1) + 1
        with self.assertRaises(TypeError):
            Money(1) * 1.5
        with self.assertRaises(TypeError):
            Money(1.5)
        with self.assertRaises(TypeError):
            Money(True)
        with self.assertRaises(ValueError):
            Money(1, "usd")

    def test_value_object(self):
        a = Money(100)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            a.cents = 5
        self.assertEqual(len({Money(100), Money(100), Money(100, "EUR")}), 2)
        self.assertLess(Money(1), Money(2))
        self.assertGreaterEqual(Money(2), Money(2))
        self.assertEqual(max([Money(3), Money(9), Money(1)]), Money(9))


class RecordTest(unittest.TestCase):
    def setUp(self):
        self.sub = Subscription("C00001", "basic", "one-year", Money(2999),
                                "electronic", D(2024, 1, 31))

    def test_subscription(self):
        self.assertTrue(self.sub.is_active(D(2024, 1, 31)))
        self.assertFalse(self.sub.is_active(D(2024, 1, 30)))
        self.assertEqual(self.sub.tenure_months(D(2024, 2, 29)), 0)
        self.assertEqual(self.sub.tenure_months(D(2024, 3, 31)), 2)
        self.assertIs(self.sub.cancel(D(2024, 6, 1)), self.sub)
        self.assertFalse(self.sub.is_active(D(2024, 6, 1)))
        self.assertEqual(self.sub.tenure_months(D(2025, 1, 1)), 4)
        with self.assertRaises(ValueError):
            self.sub.cancel(D(2024, 7, 1))

    def test_invariants_checked(self):
        with self.assertRaises(ValueError):
            Subscription("C00001", "gold", "one-year", Money(1), "electronic",
                         D(2024, 1, 1))
        with self.assertRaises(ValueError):
            Invoice("I000001", "C00001", D(2024, 2, 1), Money(100), D(2024, 1, 1))
        with self.assertRaises(ValueError):
            Customer("C1", "A B", "a@b.c", D(2024, 1, 1), "north", "01234", 1980)

    def test_invoice(self):
        paid = Invoice("I000001", "C00001", D(2024, 2, 1), Money(100), D(2024, 2, 5))
        open_ = dataclasses.replace(paid, paid_date=None)
        self.assertTrue(paid.is_paid)
        self.assertEqual(paid.days_to_pay(), 4)
        self.assertFalse(open_.is_paid)
        self.assertIsNone(open_.days_to_pay())

    def test_company(self):
        company = Company.from_raw(make_company())
        self.assertEqual(len(company.customers), 2000)
        self.assertEqual(company.revenue(), Money(162_859_785))
        self.assertEqual(company.revenue(2025), Money(57_062_189))
        self.assertEqual(len(company.active_on(D(2025, 12, 31))), 1058)


class HashMapTest(unittest.TestCase):
    def test_behaves_like_dict(self):
        h, d = HashMap(), {}
        for i in range(200):
            h[f"k{i}"] = i
            d[f"k{i}"] = i
        for i in range(0, 200, 3):
            del h[f"k{i}"]
            del d[f"k{i}"]
        h["k1"] = "changed"
        d["k1"] = "changed"
        self.assertEqual(len(h), len(d))
        self.assertEqual(h, d)
        self.assertEqual(sorted(h), sorted(d))
        self.assertEqual(sorted(h.items(), key=str), sorted(d.items(), key=str))
        self.assertIn("k1", h)
        self.assertNotIn("k0", h)
        self.assertEqual(h.get("k0", -1), -1)
        with self.assertRaises(KeyError):
            h["k0"]
        with self.assertRaises(KeyError):
            del h["k0"]

    def test_resizing_keeps_load_factor(self):
        h = HashMap(capacity=1)
        for i in range(1000):
            h[i] = i * i
            self.assertLessEqual(h.load_factor, 0.75)
        self.assertEqual(h[999], 998001)
        self.assertEqual(sum(h.stats()["chains"].values()), h.capacity)

    def test_construction_repr_pop(self):
        h = HashMap({"a": 1})
        self.assertEqual(repr(h), "HashMap({'a': 1})")
        self.assertEqual(HashMap([("a", 1)]), h)
        self.assertEqual(h.pop("a"), 1)
        self.assertEqual(h.pop("a", None), None)
        with self.assertRaises(KeyError):
            h.pop("a")
        with self.assertRaises(TypeError):
            hash(h)
        with self.assertRaises(TypeError):
            h[[1, 2]] = 3
        with self.assertRaises(ValueError):
            HashMap(capacity=0)


if __name__ == "__main__":
    unittest.main()
