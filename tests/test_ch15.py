"""Tests for Chapter 15: property-based testing and the command-line interface.

Run it from the folder that contains tests/ and tinykit/:
    python -m unittest tests.test_ch15
"""
import contextlib
import copy
import datetime as dt
import io
import os
import random
import subprocess
import sys
import unittest

from tinykit import cli
from tinykit.data import END, make_company
from tinykit.proptest import (Gen, PropertyFailed, dates, find_failure, given,
                              integers, lists, sampled_from, shrink_failure, text)

_COMPANY = None
LABS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def company():
    """The default company, generated once for the whole module."""
    global _COMPANY
    if _COMPANY is None:
        _COMPANY = make_company()
    return _COMPANY


def buggy_add_months(day, n):
    """Chapter 15's planted bug: month 0 for December."""
    year = day.year + (day.month + n) // 12
    month = (day.month + n) % 12
    return day.replace(year=year, month=month)


def lands_n_months_later(year, month, day, n):
    start = dt.date(year, month, day)
    later = buggy_add_months(start, n)
    months = (later.year - start.year) * 12 + (later.month - start.month)
    assert months == n and later.day == day, f"got {later}"


def run_cli(*argv):
    """Runs cli.main(argv) and returns (status, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = cli.main(list(argv))
        except SystemExit as exc:  # argparse exits on usage errors
            status = exc.code
    return status, out.getvalue(), err.getvalue()


class TestGenerators(unittest.TestCase):
    def test_draws_stay_in_range(self):
        rng = random.Random(1)
        cases = [(integers(-5, 7), lambda v: -5 <= v <= 7),
                 (text("xyz", 4), lambda s: len(s) <= 4 and set(s) <= set("xyz")),
                 (lists(integers(0, 3), 5), lambda xs: len(xs) <= 5
                  and all(0 <= x <= 3 for x in xs)),
                 (dates(dt.date(2024, 2, 27), dt.date(2024, 3, 2)),
                  lambda d: dt.date(2024, 2, 27) <= d <= dt.date(2024, 3, 2)),
                 (sampled_from("abc"), lambda v: v in "abc")]
        for gen, ok in cases:
            for _ in range(300):
                value = gen.draw(rng)
                with self.subTest(value=value):
                    self.assertTrue(ok(value))

    def test_boundaries_are_drawn(self):
        rng = random.Random(0)
        values = {integers(-1000, 1000).draw(rng) for _ in range(500)}
        self.assertTrue({-1000, 0, 1000} <= values)

    def test_empty_ranges_rejected(self):
        with self.assertRaises(ValueError):
            integers(5, 4)
        with self.assertRaises(ValueError):
            sampled_from([])

    def test_integer_shrinks_toward_zero_or_nearest_end(self):
        self.assertEqual(integers(-100, 100).shrink(11), [0, 6, 9, 10])
        self.assertEqual(integers(-100, 100).shrink(-11), [0, -6, -9, -10])
        self.assertEqual(integers(5, 100).shrink(9), [5, 7, 8])
        self.assertEqual(integers(-100, 100).shrink(0), [])

    def test_list_shrinks_are_smaller(self):
        gen = lists(integers(0, 9))
        candidates = gen.shrink([3, 0, 7])
        self.assertEqual(candidates[0], [])
        self.assertIn([0, 7], candidates)
        self.assertIn([0, 0, 7], candidates)
        self.assertTrue(all(c != [3, 0, 7] for c in candidates))
        self.assertEqual(gen.shrink([]), [])

    def test_text_and_dates_shrink(self):
        self.assertIn("ab", text("abc").shrink("cab"))
        lo = dt.date(2020, 1, 1)
        self.assertEqual(dates(lo, END).shrink(lo + dt.timedelta(days=3)),
                         [lo, lo + dt.timedelta(days=2)])


class TestFinding(unittest.TestCase):
    def test_passing_property_returns_none(self):
        self.assertIsNone(find_failure(lambda xs: self.assertEqual(
            sorted(sorted(xs)), sorted(xs)), [lists(integers(-50, 50))]))

    def test_finds_and_shrinks_planted_bug(self):
        gens = [integers(2020, 2025), integers(1, 12), integers(1, 28),
                integers(0, 120)]
        failure = find_failure(lands_n_months_later, gens, runs=200, seed=0)
        self.assertIsNotNone(failure)
        year, month, day, n = failure.shrunk
        self.assertEqual((month + n) % 12, 0)
        self.assertEqual((year, day), (2020, 1))
        self.assertIsInstance(failure.error, ValueError)
        self.assertIn("shrunk in", str(failure))

    def test_same_seed_same_failure(self):
        gens = [integers(2020, 2025), integers(1, 12), integers(1, 28),
                integers(0, 120)]
        first = find_failure(lands_n_months_later, gens, seed=3)
        second = find_failure(lands_n_months_later, gens, seed=3)
        self.assertEqual((first.run, first.original, first.shrunk),
                         (second.run, second.original, second.shrunk))

    def test_shrinking_reaches_a_minimal_list(self):
        def no_big_numbers(xs):
            assert all(x < 50 for x in xs)
        failure = find_failure(no_big_numbers, [lists(integers(0, 100), 20)])
        self.assertEqual(failure.shrunk, ([50],))

    def test_shrink_failure_stops_when_nothing_fails(self):
        never = Gen(lambda rng: 1, lambda v: [0])
        args, error, steps = shrink_failure(lambda v: 1 / v, [never], (0,),
                                            ZeroDivisionError())
        self.assertEqual((args, steps), ((0,), 0))

    def test_given_raises_assertion_error_subclass(self):
        @given(integers(0, 10), runs=50)
        def below_ten(n):
            assert n < 10

        with self.assertRaises(PropertyFailed) as caught:
            below_ten()
        self.assertIsInstance(caught.exception, AssertionError)
        self.assertIn("(10)", str(caught.exception))
        self.assertEqual(below_ten.__name__, "below_ten")

    @given(integers(-10**9, 10**9), integers(1, 50), runs=100)
    def test_given_works_on_methods(self, total, parts):
        base, extra = divmod(total, parts)
        shares = [base + 1] * extra + [base] * (parts - extra)
        self.assertEqual(sum(shares), total)
        self.assertLessEqual(max(shares) - min(shares), 1)


class TestDataProperties(unittest.TestCase):
    def test_default_company_has_no_problems(self):
        self.assertEqual(cli.find_problems(company()), [])

    @given(integers(0, 10**6), integers(1, 120), runs=20, seed=15)
    def test_random_companies_keep_their_promises(self, seed, n):
        self.assertEqual(cli.find_problems(make_company(seed, n)), [])

    def test_find_problems_detects_corruption(self):
        broken = copy.deepcopy(company())
        broken["invoices"][5]["invoice_date"] += dt.timedelta(days=1)
        broken["tickets"][0], broken["tickets"][1] = (broken["tickets"][1],
                                                      broken["tickets"][0])
        broken["customers"][1]["customer_id"] = broken["customers"][0]["customer_id"]
        problems = cli.find_problems(broken)
        text_ = "\n".join(problems)
        self.assertIn("customers: 1 duplicate ids", text_)
        self.assertIn(broken["invoices"][5]["invoice_id"], text_)
        self.assertIn("tickets: 1 opened before", text_)

    def test_same_day_referral_is_allowed(self):
        same_day = [c for c in company()["customers"] if c["customer_id"] == "C00025"]
        self.assertEqual(same_day[0]["referred_by"], "C00024")
        self.assertNotIn("C00025", "\n".join(cli.find_problems(company())))


class TestCli(unittest.TestCase):
    @given(integers(-10**12, 10**12), runs=300)
    def test_format_cents_keeps_the_digits(self, cents):
        written = cli.format_cents(cents)
        digits = written.translate(str.maketrans("", "", "-$,."))
        self.assertEqual(int(digits), abs(cents))
        self.assertEqual(written.startswith("-"), cents < 0)

    def test_format_cents_examples(self):
        self.assertEqual(cli.format_cents(162859785), "$1,628,597.85")
        self.assertEqual(cli.format_cents(-5), "-$0.05")
        self.assertEqual(cli.format_cents(0), "$0.00")

    def test_summary(self):
        status, out, _ = run_cli("summary")
        self.assertEqual(status, 0)
        self.assertIn("2,000", out)
        self.assertIn("$1,628,597.85", out)

    def test_revenue_matches_the_data(self):
        status, out, _ = run_cli("revenue", "--year", "2025")
        self.assertEqual(status, 0)
        self.assertIn("2025-12  1,013 invoices", out)
        self.assertIn("$570,621.89", out)
        rows = cli.revenue(company(), 2024)
        self.assertEqual(sum(cents for _, _, cents in rows), 41725025)

    def test_revenue_outside_the_data_is_an_error(self):
        status, out, err = run_cli("revenue", "--year", "2019")
        self.assertEqual((status, out), (cli.EXIT_PROBLEM, ""))
        self.assertIn("no invoices in 2019", err)

    def test_tickets(self):
        rows = dict((key, count) for key, count, _ in cli.tickets(company()))
        self.assertEqual(rows, {"account": 1863, "billing": 2287,
                                "cancellation": 657, "technical": 3266})
        by_priority = cli.tickets(company(), "billing")
        self.assertEqual(sum(count for _, count, _ in by_priority), 2287)
        status, out, _ = run_cli("tickets", "--category", "billing")
        self.assertEqual(status, 0)
        self.assertTrue(out.startswith("priority"))

    def test_check_passes(self):
        self.assertEqual(run_cli("check")[:2], (0, "no problems found\n"))

    def test_usage_errors_exit_with_2(self):
        for argv in [(), ("revenue",), ("tickets", "--category", "refunds"),
                     ("--customers", "0", "summary"), ("bogus",)]:
            with self.subTest(argv=argv):
                status, _, err = run_cli(*argv)
                self.assertEqual(status, cli.EXIT_USAGE)
                self.assertIn("usage:", err)

    def test_verbose_logs_to_stderr(self):
        status, out, err = run_cli("-v", "--customers", "30", "summary")
        self.assertEqual(status, 0)
        self.assertIn("INFO tinykit.cli: simulated 30 customers", err)
        self.assertNotIn("INFO", out)

    def test_runs_as_a_module(self):
        done = subprocess.run([sys.executable, "-m", "tinykit.cli", "--customers",
                               "40", "summary"], cwd=LABS, capture_output=True,
                              text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(done.stdout.startswith("customers"))


if __name__ == "__main__":
    unittest.main()
