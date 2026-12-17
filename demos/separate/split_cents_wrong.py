"""Chapter 15 demonstration: Listing 15.3.

Generated from the chapter, so it matches the printed code.
It prints nothing by itself. Copy its function over the one in cents.py,
then run test_cents.py: the tests fail on purpose.
"""


# ---- Listing 15.3 ----
def split_cents(total: int, parts: int) -> list[int]:
    """Splits total cents into parts shares that differ by at most one cent."""
    if parts < 1:
        raise ValueError(f"parts must be at least 1, not {parts}")
    return [round(total / parts)] * parts
