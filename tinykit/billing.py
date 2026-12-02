"""A billing calendar: billing dates, proration, and payment status (Chapter 3).

The company bills each customer monthly, starting the month after signup,
on day min(signup day, 28) of each month. Every date is a datetime.date,
and every amount of money is an int number of cents.

    is_leap(year)                                   -> bool
    days_in_month(year, month)                      -> int
    add_months(day, n)                              -> date
    billing_dates(signup, until, end)               -> list of dates
    prorate(cents, start, end, stop)                -> int cents
    payment_status(invoice_date, paid_date, today)  -> str
    days_late(invoice_date, paid_date, today)       -> int
"""
import datetime

BILLING_DAY_CAP = 28  # no month is shorter than 28 days
DUE_DAYS = 14         # an invoice is due 14 days after its date


def is_leap(year):
    """Return True if year is a leap year in the Gregorian calendar."""
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def days_in_month(year, month):
    """Return the number of days in the given month of the given year.

    Raises ValueError if month is not 1 to 12.
    """
    if not 1 <= month <= 12:
        raise ValueError(f"month must be 1 to 12, not {month}")
    if month == 2:
        if is_leap(year):
            return 29
        return 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


def add_months(day, n):
    """Return the date n months after day (n may be negative).

    If the result's month is too short for day's day number, the result is
    clamped to the last day of that month: add_months(Jan 31, 1) is Feb 28
    or Feb 29.
    """
    # Count months from year 0 so that one division finds year
    # and month.
    index = day.year * 12 + (day.month - 1) + n
    year, month0 = divmod(index, 12)
    month = month0 + 1
    last = days_in_month(year, month)
    return datetime.date(year, month, min(day.day, last))


def billing_dates(signup, until, end):
    """Return the customer's billing dates, in order.

    Month k of service starts on add_months(signup, k), the k-th monthly
    anniversary. Its bill is dated add_months(anchor, k), where anchor is
    signup with its day capped at 28. Bills are issued for k = 1, 2, ...
    while the anniversary is on or before until and, if end is not None,
    strictly before end (the day the subscription ended).
    """
    if until < signup:
        raise ValueError(f"until ({until}) is before signup ({signup})")
    anchor = signup.replace(day=min(signup.day, BILLING_DAY_CAP))
    dates = []
    k = 1
    # the day service month k starts
    period = add_months(signup, k)
    day = add_months(anchor, k)     # the day month k is billed
    # Invariant: dates holds the bills for months 1 to k - 1, in
    # order.
    # Variant: the number of months from period to until, which
    # falls by 1.
    while period <= until and (end is None or period < end):
        dates.append(day)
        k += 1
        period = add_months(signup, k)
        day = add_months(anchor, k)
    return dates


def prorate(cents, start, end, stop):
    """Return the part of a period's charge for service from start to stop.

    The billing period runs from start up to, but not including, end, and
    costs cents. Service covers the days from start up to, but not
    including, stop. The result is rounded to the nearest cent, with
    halves rounded up.

    Raises ValueError if cents is negative, the period is empty, or stop
    is outside the period.
    """
    if cents < 0:
        raise ValueError(f"cents must not be negative, not {cents}")
    if end <= start:
        raise ValueError(f"empty period: end ({end}) is not after {start}")
    if not start <= stop <= end:
        raise ValueError(f"stop ({stop}) must be from {start} to {end}")
    used = (stop - start).days
    period = (end - start).days
    # Exact integer rounding: floor(cents * used / period +
    # 1/2).
    return (2 * cents * used + period) // (2 * period)


def payment_status(invoice_date, paid_date, today):
    """Classify an invoice as "paid on time", "paid late", "overdue", or "open".

    An invoice is due DUE_DAYS days after its date. paid_date is None if the
    invoice hasn't been paid by today.

    Raises TypeError if paid_date is neither a date nor None, and ValueError
    if it is before the invoice date or after today.
    """
    due = invoice_date + datetime.timedelta(days=DUE_DAYS)
    match paid_date:
        case None if today <= due:
            return "open"
        case None:
            return "overdue"
        case datetime.date():
            if paid_date < invoice_date:
                raise ValueError(f"paid {paid_date}, before invoice {invoice_date}")
            if paid_date > today:
                raise ValueError(f"paid {paid_date}, after today {today}")
            if paid_date <= due:
                return "paid on time"
            return "paid late"
        case _:
            raise TypeError("paid_date must be a date or None, "
                            f"not {type(paid_date).__name__}")


def days_late(invoice_date, paid_date, today):
    """Return how many days after its due date an invoice was paid.

    For an unpaid invoice, count up to today. The result is 0 for an
    invoice paid on time or not yet due.
    """
    due = invoice_date + datetime.timedelta(days=DUE_DAYS)
    if paid_date is None:
        stop = today
    else:
        stop = paid_date
    late = (stop - due).days
    if late < 0:
        return 0
    return late
