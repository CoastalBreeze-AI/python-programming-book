"""Tests for tinykit.billing (Chapter 3).

Run it from the folder that contains tests/ and tinykit/:
    python -m unittest tests.test_ch03
"""
import datetime
import random
import unittest

from tinykit.billing import (BILLING_DAY_CAP, DUE_DAYS, add_months,
                             billing_dates, days_in_month, days_late, is_leap,
                             payment_status, prorate)
from tinykit.data import END, SNAPSHOT, make_company

D = datetime.date


class CalendarTest(unittest.TestCase):
    def test_is_leap(self):
        cases = {2024: True, 2023: False, 1900: False, 2000: True, 2100: False,
                 2400: True, 1996: True, 2008: True}
        for year, expected in cases.items():
            with self.subTest(year=year):
                self.assertEqual(is_leap(year), expected)

    def test_days_in_month_matches_datetime(self):
        for year in (1900, 2000, 2023, 2024):
            for month in range(1, 13):
                with self.subTest(year=year, month=month):
                    n = days_in_month(year, month)
                    last = D(year, month, n)
                    self.assertEqual((last + datetime.timedelta(days=1)).day, 1)

    def test_days_in_month_rejects_bad_month(self):
        for month in (0, 13, -1):
            with self.subTest(month=month):
                with self.assertRaises(ValueError):
                    days_in_month(2024, month)


class AddMonthsTest(unittest.TestCase):
    def test_examples(self):
        cases = [
            (D(2024, 1, 31), 1, D(2024, 2, 29)),
            (D(2023, 1, 31), 1, D(2023, 2, 28)),
            (D(2024, 1, 31), 2, D(2024, 3, 31)),
            (D(2024, 3, 31), -1, D(2024, 2, 29)),
            (D(2024, 12, 15), 1, D(2025, 1, 15)),
            (D(2025, 1, 15), -1, D(2024, 12, 15)),
            (D(2024, 2, 29), 12, D(2025, 2, 28)),
            (D(2024, 2, 29), 48, D(2028, 2, 29)),
            (D(2024, 5, 10), 0, D(2024, 5, 10)),
            (D(2020, 1, 1), 71, D(2025, 12, 1)),
        ]
        for day, n, expected in cases:
            with self.subTest(day=day, n=n):
                self.assertEqual(add_months(day, n), expected)

    def test_random_postconditions(self):
        rng = random.Random(3)
        first = D(1900, 1, 1).toordinal()
        last = D(2100, 12, 31).toordinal()
        for _ in range(2000):
            day = D.fromordinal(rng.randint(first, last))
            n = rng.randint(-60, 60)
            result = add_months(day, n)
            apart = (result.year - day.year) * 12 + result.month - day.month
            self.assertEqual(apart, n)
            self.assertEqual(result.day,
                             min(day.day, days_in_month(result.year,
                                                        result.month)))

    def test_same_seed_same_cases(self):
        a = random.Random(42)
        b = random.Random(42)
        for _ in range(10):
            self.assertEqual(a.randint(1, 31), b.randint(1, 31))


class BillingDatesTest(unittest.TestCase):
    def test_starts_month_after_signup(self):
        dates = billing_dates(D(2025, 3, 14), D(2025, 6, 30), None)
        self.assertEqual(dates, [D(2025, 4, 14), D(2025, 5, 14),
                                 D(2025, 6, 14)])

    def test_day_capped_at_28(self):
        dates = billing_dates(D(2025, 1, 31), D(2025, 5, 31), None)
        self.assertEqual(dates, [D(2025, 2, 28), D(2025, 3, 28),
                                 D(2025, 4, 28), D(2025, 5, 28)])
        for day in dates:
            self.assertLessEqual(day.day, BILLING_DAY_CAP)

    def test_end_date_is_exclusive(self):
        dates = billing_dates(D(2025, 1, 10), END, D(2025, 3, 10))
        self.assertEqual(dates, [D(2025, 2, 10)])
        dates = billing_dates(D(2025, 1, 10), END, D(2025, 3, 11))
        self.assertEqual(dates, [D(2025, 2, 10), D(2025, 3, 10)])

    def test_no_bill_when_cancelled_before_anniversary(self):
        # Signed up on the 30th, cancelled on the 29th: the bill for the
        # month starting on the 30th (dated the 28th) is never issued.
        dates = billing_dates(D(2022, 1, 30), END, D(2022, 3, 29))
        self.assertEqual(dates, [D(2022, 2, 28)])

    def test_until_before_signup(self):
        with self.assertRaises(ValueError):
            billing_dates(D(2025, 5, 1), D(2025, 4, 1), None)

    def test_regenerated_dates_match_company_invoices(self):
        company = make_company()
        actual = {}
        for invoice in company["invoices"]:
            actual.setdefault(invoice["customer_id"], []).append(
                invoice["invoice_date"])
        total = 0
        for sub in company["subscriptions"]:
            expected = billing_dates(sub["start_date"], END, sub["end_date"])
            total += len(expected)
            with self.subTest(customer=sub["customer_id"]):
                self.assertEqual(expected, actual.get(sub["customer_id"], []))
        self.assertEqual(total, len(company["invoices"]))
        self.assertEqual(total, 30060)


class ProrateTest(unittest.TestCase):
    def test_whole_and_empty(self):
        start, end = D(2025, 2, 14), D(2025, 3, 14)
        self.assertEqual(prorate(5499, start, end, end), 5499)
        self.assertEqual(prorate(5499, start, end, start), 0)

    def test_rounding_half_up(self):
        # 1 cent over 2 days, 1 day used: exactly half a cent, rounded up.
        self.assertEqual(prorate(1, D(2025, 1, 1), D(2025, 1, 3),
                                 D(2025, 1, 2)), 1)
        # 30 days, 10 used, 100 cents: 33.33... rounds to 33.
        self.assertEqual(prorate(100, D(2025, 4, 1), D(2025, 5, 1),
                                 D(2025, 4, 11)), 33)

    def test_parts_add_up(self):
        start, end, stop = D(2024, 2, 1), D(2024, 3, 1), D(2024, 2, 11)
        used = prorate(7999, start, end, stop)
        self.assertEqual(used, round(7999 * 10 / 29))

    def test_rejects_bad_input(self):
        start, end = D(2025, 2, 1), D(2025, 3, 1)
        with self.assertRaises(ValueError):
            prorate(-1, start, end, start)
        with self.assertRaises(ValueError):
            prorate(100, start, start, start)
        with self.assertRaises(ValueError):
            prorate(100, start, end, D(2025, 3, 2))
        with self.assertRaises(ValueError):
            prorate(100, start, end, D(2025, 1, 31))


class PaymentStatusTest(unittest.TestCase):
    def test_four_statuses(self):
        day = D(2025, 11, 1)
        due = day + datetime.timedelta(days=DUE_DAYS)
        today = D(2025, 12, 31)
        self.assertEqual(payment_status(day, day, today), "paid on time")
        self.assertEqual(payment_status(day, due, today), "paid on time")
        self.assertEqual(payment_status(day, due + datetime.timedelta(days=1),
                                        today), "paid late")
        self.assertEqual(payment_status(day, None, today), "overdue")
        self.assertEqual(payment_status(day, None, due), "open")

    def test_errors(self):
        day = D(2025, 11, 1)
        with self.assertRaises(ValueError):
            payment_status(day, D(2025, 10, 31), D(2025, 12, 1))
        with self.assertRaises(ValueError):
            payment_status(day, D(2025, 12, 2), D(2025, 12, 1))
        with self.assertRaises(TypeError):
            payment_status(day, "2025-11-02", D(2025, 12, 1))

    def test_days_late(self):
        day = D(2025, 11, 1)
        self.assertEqual(days_late(day, D(2025, 11, 15), SNAPSHOT), 0)
        self.assertEqual(days_late(day, D(2025, 11, 20), SNAPSHOT), 5)
        self.assertEqual(days_late(day, None, D(2025, 11, 10)), 0)
        self.assertEqual(days_late(day, None, D(2025, 11, 25)), 10)

    def test_company_counts(self):
        company = make_company()
        counts = {"paid on time": 0, "paid late": 0, "overdue": 0, "open": 0}
        for invoice in company["invoices"]:
            status = payment_status(invoice["invoice_date"],
                                    invoice["paid_date"], SNAPSHOT)
            counts[status] += 1
        self.assertEqual(counts["overdue"] + counts["open"], 407)
        self.assertEqual(sum(counts.values()), 30060)


if __name__ == "__main__":
    unittest.main()
