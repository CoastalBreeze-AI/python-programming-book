"""Chapter 15 demonstration: Listing 15.7.

Generated from the chapter, so it matches the printed code.
It stops with a ValueError on purpose.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/separate/bills.py
"""


# ---- Listing 15.7 ----
import datetime as dt


def add_months(day: dt.date, n: int) -> dt.date:
    """Returns the date n months after day (a billing day, so day.day <= 28)."""
    year = day.year + (day.month + n) // 12
    month = (day.month + n) % 12
    return day.replace(year=year, month=month)


def billing_dates(signup: dt.date, count: int) -> list[dt.date]:
    """The first count billing dates after signup, from the next month on."""
    first = signup.replace(day=min(signup.day, 28))
    return [add_months(first, k) for k in range(1, count + 1)]


print(billing_dates(dt.date(2025, 9, 30), 3))
