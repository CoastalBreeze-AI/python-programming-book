"""Exact money for the company's back office (Chapter 2).

Every amount is an int number of cents. Text becomes cents in parse_money,
cents become text in format_money, and every multiplication by a rate goes
through decimal.Decimal, so no float ever touches a balance.
"""
from decimal import ROUND_HALF_UP, Decimal

# quantize to whole cents, since amounts are in cents
ONE_CENT = Decimal(1)


def parse_money(text):
    """Converts text such as "$1,234.50" or "-3.20" to an int number of cents.

    Accepts surrounding spaces, an optional minus sign, an optional dollar
    sign, ASCII digits with optional thousands commas, and at most two digits
    after a decimal point. Raises ValueError for anything else.
    """
    body = text.strip()
    negative = body.startswith("-")
    body = body.removeprefix("-").removeprefix("$")
    whole, point, fraction = body.partition(".")
    digits = whole.replace(",", "")
    # Each test runs only if the ones before it passed
    # (short-circuit), so
    # int(digits) is never called on text that isn't made of
    # digits.
    valid = (digits.isascii() and digits.isdecimal()
             and (fraction == "" or (fraction.isascii() and fraction.isdecimal()))
             and len(fraction) <= 2
             and not (point == "." and fraction == "")
             and ("," not in whole or whole == f"{int(digits):,}"))
    if not valid:
        raise ValueError(f"not an amount of money: {text!r}")
    cents = int(digits) * 100 + int(fraction.ljust(2, "0"))
    if negative:
        return -cents
    else:
        return cents


def format_money(cents):
    """Formats an int number of cents as dollars: 123450 -> "$1,234.50".

    Negative amounts get a leading minus sign: -320 -> "-$3.20". Raises
    TypeError if cents isn't an int, so a float can't slip into a report.
    """
    if not isinstance(cents, int):
        raise TypeError(f"cents must be an int, not {type(cents).__name__}")
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rest:02d}"


def apply_rate(cents, rate):
    """Returns cents times rate, rounded to a whole cent, halves away from zero.

    The rate is a string such as "0.0825" (8.25 percent), an int, or a
    Decimal. A float is refused, because a float rate already carries a
    binary rounding error before any arithmetic happens.
    """
    if isinstance(rate, float):
        raise TypeError(f"pass the rate as a string, such as {str(rate)!r}")
    exact = Decimal(cents) * Decimal(rate)
    return int(exact.quantize(ONE_CENT, rounding=ROUND_HALF_UP))


def add_tax(cents, rate):
    """Returns cents plus tax at rate, with the tax rounded by apply_rate."""
    return cents + apply_rate(cents, rate)


def split_cents(total, n):
    """Splits total cents into n parts that differ by at most one cent.

    The parts always add up to total. The first total % n parts get the
    extra cents (the largest-remainder method): split_cents(1000, 3) is
    [334, 333, 333]. Raises ValueError if n is less than 1.
    """
    if n < 1:
        raise ValueError(f"cannot split into {n} parts")
    base, extra = divmod(total, n)
    return [base + 1] * extra + [base] * (n - extra)
