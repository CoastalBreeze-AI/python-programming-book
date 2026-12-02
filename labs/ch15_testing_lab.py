"""Chapter 15 lab: Listings 15.6, 15.22, 15.26, 15.23.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch15_testing_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 15.6 ----
import datetime as dt
import random


def add_months(day: dt.date, n: int) -> dt.date:
    """Returns the date n months after day (a billing day, so day.day <= 28)."""
    year = day.year + (day.month + n) // 12
    month = (day.month + n) % 12
    return day.replace(year=year, month=month)


def months_apart(a: dt.date, b: dt.date) -> int:
    """The number of calendar months from a to b."""
    return (b.year - a.year) * 12 + (b.month - a.month)


rng = random.Random(0)
for run in range(1, 201):
    day = dt.date(rng.randint(2020, 2025), rng.randint(1, 12), rng.randint(1, 28))
    n = rng.randint(0, 120)
    try:
        later = add_months(day, n)
        assert months_apart(day, later) == n, f"{later} is not {n} months later"
        assert later.day == day.day, f"{later} moved the day of the month"
    except Exception as exc:
        print(f"run {run}: add_months({day}, {n}) raised {type(exc).__name__}: {exc}")
        break
else:
    print("all 200 runs passed")


# ---- Listing 15.22 ----
from tinykit.proptest import find_failure, integers


def lands_n_months_later(year: int, month: int, day: int, n: int) -> None:
    start = dt.date(year, month, day)
    later = add_months(start, n)
    months = (later.year - start.year) * 12 + (later.month - start.month)
    assert months == n and later.day == day, f"got {later}"


gens = [integers(2020, 2025), integers(1, 12), integers(1, 28), integers(0, 120)]
print(find_failure(lands_n_months_later, gens, runs=200, seed=0))


# ---- Listing 15.26 ----
from tinykit.data import make_company
from tinykit.proptest import find_failure, integers


def referrers_signed_up_earlier(seed: int, n_customers: int) -> None:
    customers = make_company(seed=seed, n_customers=n_customers)["customers"]
    signups = {c["customer_id"]: c["signup_date"] for c in customers}
    for c in customers:
        if c["referred_by"] is not None:
            referrer = c["referred_by"]
            assert signups[referrer] < c["signup_date"], (
                f"{c['customer_id']} ({c['signup_date']}) was referred by "
                f"{referrer} ({signups[referrer]})")


print(find_failure(referrers_signed_up_earlier,
                   [integers(0, 10**6), integers(1, 2000)], runs=50, seed=15))


# ---- Listing 15.23 ----
import unittest

from tinykit.cli import format_cents
from tinykit.proptest import given, integers, lists


def parse_cents(text: str) -> int:
    """Parses '$1,234.56' (as format_cents writes it) back to cents."""
    dollars, cents = text.replace("$", "").replace(",", "").split(".")
    return int(dollars) * 100 + int(cents)


class TestMoneyProperties(unittest.TestCase):
    @given(integers(-10**9, 10**9))
    def test_round_trip(self, cents):
        self.assertEqual(parse_cents(format_cents(cents)), cents)

    @given(lists(integers(0, 10**6), max_len=20))
    def test_digits_kept(self, amounts):
        for cents in amounts:
            digits = format_cents(cents).translate(str.maketrans("", "", "$,."))
            self.assertEqual(int(digits), cents)


if __name__ == "__main__":
    unittest.main()
