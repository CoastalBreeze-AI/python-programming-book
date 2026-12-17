"""Chapter 15 demonstration: Listing 15.1.

Generated from the chapter, so it matches the printed code.
It prints nothing; test_cents.py, beside it, tests it.
"""


# ---- Listing 15.1 ----
"""Splitting and averaging amounts of money in integer cents."""


def split_cents(total: int, parts: int) -> list[int]:
    """Splits total cents into parts shares that differ by at most one cent.

    The larger shares come first, and the shares always add up to total.

    >>> split_cents(1000, 3)
    [334, 333, 333]
    """
    if parts < 1:
        raise ValueError(f"parts must be at least 1, not {parts}")
    base, extra = divmod(total, parts)
    return [base + 1] * extra + [base] * (parts - extra)


def mean_dollars(amounts: list[int]) -> float:
    """Returns the mean of amounts in cents, in dollars, as a float."""
    if not amounts:
        raise ValueError("the mean of no amounts is undefined")
    return sum(amounts) / len(amounts) / 100
