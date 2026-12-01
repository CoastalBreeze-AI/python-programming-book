"""Tests for tinykit/pricing.py (Chapter 4)."""
import unittest

from tinykit.data import make_company
from tinykit.pricing import (amount_off, best_offer, best_price, compose,
                             first_months_free, lifetime_value, list_price,
                             no_discount, percent_off, price_table,
                             revenue_under)


class TestListPrice(unittest.TestCase):
    def test_plans(self):
        self.assertEqual(list_price("basic"), 2999)
        self.assertEqual(list_price("standard", 499), 5998)
        self.assertEqual(list_price("premium", addons_cents=1499), 9498)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            list_price("gold")
        with self.assertRaises(ValueError):
            list_price("basic", -1)


class TestDiscounts(unittest.TestCase):
    def test_percent_off_rounds_half_up(self):
        # 15 percent of 2999 is 449.85 cents, rounded to 450.
        self.assertEqual(percent_off(15)(2999, 1), 2549)
        # 50 percent of 5 cents is 2.5, rounded up to 3 off.
        self.assertEqual(percent_off(50)(5, 1), 2)
        self.assertEqual(percent_off("12.5")(1000, 7), 875)

    def test_percent_off_limits(self):
        self.assertEqual(percent_off(0)(2999, 1), 2999)
        self.assertEqual(percent_off(100)(2999, 1), 0)
        with self.assertRaises(ValueError):
            percent_off(101)
        with self.assertRaises(TypeError):
            percent_off(12.5)

    def test_months_limit(self):
        three = percent_off(20, months=3)
        self.assertEqual(three(5000, 3), 4000)
        self.assertEqual(three(5000, 4), 5000)
        five = amount_off(500, months=1)
        self.assertEqual(five(2999, 1), 2499)
        self.assertEqual(five(2999, 2), 2999)

    def test_amount_off_never_negative(self):
        self.assertEqual(amount_off(500)(300, 1), 0)
        with self.assertRaises(ValueError):
            amount_off(-1)

    def test_first_months_free(self):
        free = first_months_free(2)
        self.assertEqual([free(2999, m) for m in (1, 2, 3)], [0, 0, 2999])
        self.assertEqual(first_months_free(0)(2999, 1), 2999)

    def test_closures_are_independent(self):
        ten, twenty = percent_off(10), percent_off(20)
        self.assertEqual(ten(1000, 1), 900)
        self.assertEqual(twenty(1000, 1), 800)

    def test_compose_order_matters(self):
        cents_then_percent = compose(amount_off(1000), percent_off(50))
        percent_then_cents = compose(percent_off(50), amount_off(1000))
        self.assertEqual(cents_then_percent(5000, 1), 2000)
        self.assertEqual(percent_then_cents(5000, 1), 1500)
        self.assertEqual(compose()(5000, 1), 5000)

    def test_best_price(self):
        offers = [percent_off(10), amount_off(500), first_months_free(1)]
        self.assertEqual(best_price(5499, 1, offers), 0)
        self.assertEqual(best_price(5499, 2, offers), 4949)
        self.assertEqual(best_price(5499, 2, []), 5499)


class TestLifetimeValue(unittest.TestCase):
    def test_plain_total(self):
        self.assertEqual(lifetime_value(5998, 24), 143952)
        self.assertEqual(lifetime_value(5998, 0), 0)
        self.assertEqual(lifetime_value(2999, 12, first_months_free(1)),
                         11 * 2999)

    def test_discounting(self):
        # One payment of 10100 cents a month from now, at 1 percent, is 10000.
        self.assertEqual(lifetime_value(10100, 1, monthly_rate="0.01"), 10000)
        value = lifetime_value(5998, 24, monthly_rate="0.01")
        self.assertLess(value, 143952)
        self.assertEqual(value, 127418)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            lifetime_value(5998, -1)
        with self.assertRaises(TypeError):
            lifetime_value(5998, 12, monthly_rate=0.01)


class TestBestOffer(unittest.TestCase):
    def test_choice_depends_on_price(self):
        offers = {"free": first_months_free(2), "five": amount_off(500)}
        self.assertEqual(best_offer(2999, 12, **offers), "five")
        self.assertEqual(best_offer(5499, 12, **offers), "free")

    def test_any_name_allowed(self):
        self.assertEqual(best_offer(2999, 12, months=no_discount), "months")

    def test_tie_goes_to_first(self):
        self.assertEqual(best_offer(1000, 2, a=percent_off(50),
                                    b=amount_off(500)), "a")

    def test_no_offers(self):
        with self.assertRaises(ValueError):
            best_offer(2999, 12)


class TestCompany(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.company = make_company()

    def test_revenue_unchanged_without_discount(self):
        invoices = self.company["invoices"]
        self.assertEqual(revenue_under(invoices, no_discount), 162859785)

    def test_first_month_free_removes_first_invoices(self):
        invoices = self.company["invoices"]
        firsts = {}
        for invoice in invoices:
            firsts.setdefault(invoice["customer_id"], invoice["amount_cents"])
        expected = 162859785 - sum(firsts.values())
        self.assertEqual(revenue_under(invoices, first_months_free(1)),
                         expected)

    def test_price_table(self):
        subscriptions = self.company["subscriptions"]
        table = price_table(subscriptions, no_discount)
        self.assertEqual(len(table), 2000)
        first = subscriptions[0]
        self.assertEqual(table[first["customer_id"]], first["monthly_cents"])


if __name__ == "__main__":
    unittest.main()
