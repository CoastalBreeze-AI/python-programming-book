"""Plan prices, discounts as composable functions, and lifetime value (Chapter 4).

A discount is any function from a monthly price in cents and a billing month
(1 for the first paid month) to the discounted price in cents.
"""
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal

from tinykit.data import PLAN_PRICE_CENTS

Discount = Callable[[int, int], int]


def list_price(plan: str, addons_cents: int = 0) -> int:
    """Returns the monthly list price of a plan plus add-ons, in cents.

    Raises ValueError for an unknown plan or a negative add-on amount.
    """
    if plan not in PLAN_PRICE_CENTS:
        known = ", ".join(PLAN_PRICE_CENTS)
        raise ValueError(f"unknown plan {plan!r}; expected one of: {known}")
    if addons_cents < 0:
        raise ValueError(f"addons_cents must be >= 0, got {addons_cents}")
    return PLAN_PRICE_CENTS[plan] + addons_cents


def _to_decimal(number: int | str, name: str) -> Decimal:
    """Converts an int or a decimal string to Decimal, refusing floats."""
    if isinstance(number, float):
        raise TypeError(f"{name} must be an int or a str such as '12.5', "
                        f"not a float")
    return Decimal(str(number))


def _round_cents(amount: Decimal) -> int:
    """Rounds a Decimal amount of cents to an int, halves away from zero.

    This repeats the rounding rule of Chapter 2's apply_rate on purpose, so
    that this module depends only on tinykit.data.
    """
    return int(amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def no_discount(cents: int, month: int) -> int:
    """The identity discount: returns the price unchanged."""
    return cents


def percent_off(percent: int | str, *, months: int | None = None) -> Discount:
    """Returns a discount that takes `percent` percent off the price.

    With months=None it lasts forever; otherwise it applies in billing months
    1 to `months`. The amount off is rounded to a cent, halves up.
    """
    rate = _to_decimal(percent, "percent") / 100
    if not 0 <= rate <= 1:
        raise ValueError(f"percent must be between 0 and 100, got {percent}")

    def discount(cents: int, month: int) -> int:
        if months is not None and month > months:
            return cents
        return cents - _round_cents(cents * rate)

    return discount


def amount_off(cents_off: int, *, months: int | None = None) -> Discount:
    """Returns a discount that takes a fixed number of cents off the price.

    The price never goes below zero. `months` works as in percent_off.
    """
    if cents_off < 0:
        raise ValueError(f"cents_off must be >= 0, got {cents_off}")

    def discount(cents: int, month: int) -> int:
        if months is not None and month > months:
            return cents
        return max(0, cents - cents_off)

    return discount


def first_months_free(n: int) -> Discount:
    """Returns a discount that makes billing months 1 to n free."""
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")

    def discount(cents: int, month: int) -> int:
        return 0 if month <= n else cents

    return discount


def compose(*discounts: Discount) -> Discount:
    """Returns one discount that applies `discounts` in order, left to right.

    compose() with no arguments is the same as no_discount.
    """
    def combined(cents: int, month: int) -> int:
        for discount in discounts:
            cents = discount(cents, month)
        return cents

    return combined


def best_price(cents: int, month: int, discounts: list[Discount]) -> int:
    """Returns the lowest price that any single one of `discounts` gives."""
    best = cents
    for discount in discounts:
        best = min(best, discount(cents, month))
    return best


def lifetime_value(monthly_cents: int, months: int,
                   discount: Discount | None = None, *,
                   monthly_rate: int | str = 0) -> int:
    """Returns the present value, in cents, of `months` monthly payments.

    Payment k is discount(monthly_cents, k) / (1 + monthly_rate) ** k, so a
    rate of 0 gives the plain total. The sum is rounded once, at the end.
    """
    if months < 0:
        raise ValueError(f"months must be >= 0, got {months}")
    if discount is None:
        discount = no_discount
    growth = 1 + _to_decimal(monthly_rate, "monthly_rate")
    if growth <= 0:
        raise ValueError(f"monthly_rate must be > -1, got {monthly_rate}")
    total = Decimal(0)
    for month in range(1, months + 1):
        total += discount(monthly_cents, month) / growth ** month
    return _round_cents(total)


def best_offer(monthly_cents: int, months: int, /, **offers: Discount) -> str:
    """Returns the name of the offer with the lowest lifetime value.

    That is the offer that saves the customer the most over `months` months.
    Ties go to the offer named first. Any name is allowed, even "months".
    """
    if not offers:
        raise ValueError("best_offer needs at least one offer")
    return min(offers,
               key=lambda name: lifetime_value(monthly_cents, months,
                                               offers[name]))


def price_table(subscriptions: list[dict], policy: Discount,
                month: int = 1) -> dict[str, int]:
    """Maps each subscription's customer_id to its price under `policy`."""
    table = {}
    for subscription in subscriptions:
        cents = subscription["monthly_cents"]
        table[subscription["customer_id"]] = policy(cents, month)
    return table


def revenue_under(invoices: list[dict], policy: Discount) -> int:
    """Returns total invoiced cents if `policy` had applied to every invoice.

    Invoices must be in date order, as make_company returns them.
    """
    month_of = {}
    total = 0
    for invoice in invoices:
        customer_id = invoice["customer_id"]
        month = month_of.get(customer_id, 0) + 1
        month_of[customer_id] = month
        total += policy(invoice["amount_cents"], month)
    return total
