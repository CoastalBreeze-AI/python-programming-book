"""The company's domain model: money, customers, subscriptions, invoices (Chapter 9).

The records from tinykit.data are plain dicts. This module turns them into
objects that check their own invariants when they are built, so a bad
record fails loudly at the boundary instead of quietly later. Money is a
value object: immutable, compared by value, and unwilling to mix currencies.
"""
import datetime
import functools
import re
from dataclasses import dataclass, field

from tinykit.data import CONTRACTS, PAYMENT_METHODS, PLANS, REGIONS

# Chapter 2's parse_money, repeated here on purpose so the
# module stands alone.
_MONEY = re.compile(r"(-)?\$?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?")


@functools.total_ordering
@dataclass(frozen=True, slots=True)
class Money:
    """An exact amount of money: a whole number of cents in one currency."""

    cents: int
    currency: str = "USD"

    def __post_init__(self):
        # bool is a subclass of int, but Money(True) is surely a
        # mistake.
        if not isinstance(self.cents, int) or isinstance(self.cents, bool):
            raise TypeError(f"cents must be an int, not {type(self.cents).__name__}")
        if not (len(self.currency) == 3 and self.currency.isalpha()
                and self.currency.isupper()):
            raise ValueError(f"currency must be three capital letters, "
                             f"not {self.currency!r}")

    @classmethod
    def parse(cls, text: str, currency: str = "USD") -> "Money":
        """Builds Money from text such as "$1,234.50", "12", "0.5", or "-3.20"."""
        match = _MONEY.fullmatch(text.strip())
        if match is None:
            raise ValueError(f"not an amount of money: {text!r}")
        sign, whole, frac = match.groups()
        cents = int(whole.replace(",", "")) * 100 + int((frac or "0").ljust(2, "0"))
        return cls(-cents if sign else cents, currency)

    def _check(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValueError(f"cannot combine {self.currency} and {other.currency}")

    def __add__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        self._check(other)
        return Money(self.cents + other.cents, self.currency)

    def __radd__(self, other):
        # Lets sum() start from its default of 0 without a start
        # argument.
        if other == 0:
            return self
        return NotImplemented

    def __sub__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        self._check(other)
        return Money(self.cents - other.cents, self.currency)

    def __neg__(self):
        return Money(-self.cents, self.currency)

    def __mul__(self, factor):
        # Only whole numbers: a float factor would bring back
        # rounding error.
        if not isinstance(factor, int) or isinstance(factor, bool):
            return NotImplemented
        return Money(self.cents * factor, self.currency)

    __rmul__ = __mul__

    def __lt__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        self._check(other)
        return self.cents < other.cents

    def __bool__(self):
        return self.cents != 0

    def __str__(self):
        sign = "-" if self.cents < 0 else ""
        whole, cents = divmod(abs(self.cents), 100)
        if self.currency == "USD":
            return f"{sign}${whole:,}.{cents:02d}"
        return f"{sign}{whole:,}.{cents:02d} {self.currency}"


def _check_choice(owner: str, name: str, value: str, allowed: tuple) -> None:
    if value not in allowed:
        raise ValueError(f"{owner}: {name} must be one of {allowed}, not {value!r}")


def _months_between(start: datetime.date, end: datetime.date) -> int:
    """Whole months from start to end: 0 until the first monthly anniversary."""
    months = (end.year - start.year) * 12 + end.month - start.month
    if end.day < start.day:
        months -= 1
    return max(months, 0)


@dataclass(frozen=True)
class Customer:
    """A customer of the streaming service. Frozen: customers are records."""

    customer_id: str
    name: str
    email: str
    signup_date: datetime.date
    region: str
    zip: str
    birth_year: int
    channel: str = "search"
    referred_by: str | None = None

    def __post_init__(self):
        if not re.fullmatch(r"C\d{5}", self.customer_id):
            raise ValueError(f"bad customer id {self.customer_id!r}")
        if "@" not in self.email:
            raise ValueError(f"bad email {self.email!r} for {self.customer_id}")
        _check_choice(self.customer_id, "region", self.region, REGIONS)
        if not 1900 <= self.birth_year <= self.signup_date.year:
            raise ValueError(f"birth year {self.birth_year} is impossible "
                             f"for {self.customer_id}")

    @classmethod
    def from_dict(cls, row: dict) -> "Customer":
        """Builds a Customer from one of make_company()'s customer dicts."""
        return cls(**row)


@dataclass
class Subscription:
    """A customer's subscription. Mutable, because a subscription can end."""

    customer_id: str
    plan: str
    contract: str
    monthly: Money
    payment_method: str
    start_date: datetime.date
    end_date: datetime.date | None = None

    def __post_init__(self):
        owner = self.customer_id
        _check_choice(owner, "plan", self.plan, PLANS)
        _check_choice(owner, "contract", self.contract, CONTRACTS)
        _check_choice(owner, "payment_method", self.payment_method, PAYMENT_METHODS)
        if self.end_date is not None and self.end_date <= self.start_date:
            raise ValueError(f"{self.customer_id}: end_date must be after start_date")

    @classmethod
    def from_dict(cls, row: dict) -> "Subscription":
        """Builds a Subscription from a dict with monthly_cents in cents."""
        fields = dict(row)
        fields["monthly"] = Money(fields.pop("monthly_cents"))
        return cls(**fields)

    def is_active(self, on: datetime.date) -> bool:
        """True if the subscription had started and not yet ended on that day."""
        return self.start_date <= on and (self.end_date is None or on < self.end_date)

    def tenure_months(self, on: datetime.date) -> int:
        """Whole months of service up to on, or up to the end date if earlier."""
        last = on if self.end_date is None else min(on, self.end_date)
        return _months_between(self.start_date, last)

    def cancel(self, on: datetime.date) -> "Subscription":
        """Ends the subscription on a day, checking the invariant; returns self."""
        if self.end_date is not None:
            raise ValueError(f"{self.customer_id} has already ended")
        if on <= self.start_date:
            raise ValueError(f"{self.customer_id}: end_date must be after start_date")
        self.end_date = on
        return self


@dataclass(frozen=True)
class Invoice:
    """One monthly invoice. paid_date is None while the invoice is unpaid."""

    invoice_id: str
    customer_id: str
    invoice_date: datetime.date
    amount: Money
    paid_date: datetime.date | None = None

    def __post_init__(self):
        if self.amount.cents <= 0:
            raise ValueError(f"{self.invoice_id}: amount must be positive")
        if self.paid_date is not None and self.paid_date < self.invoice_date:
            raise ValueError(f"{self.invoice_id}: paid before it was issued")

    @classmethod
    def from_dict(cls, row: dict) -> "Invoice":
        """Builds an Invoice from a dict with amount_cents in cents."""
        fields = dict(row)
        fields["amount"] = Money(fields.pop("amount_cents"))
        return cls(**fields)

    @property
    def is_paid(self) -> bool:
        """True if the invoice has been paid."""
        return self.paid_date is not None

    def days_to_pay(self) -> int | None:
        """Days from issue to payment, or None if the invoice is unpaid."""
        if self.paid_date is None:
            return None
        return (self.paid_date - self.invoice_date).days


@dataclass
class Company:
    """The company's records as objects, built from make_company()'s dicts."""

    customers: list[Customer] = field(default_factory=list)
    subscriptions: list[Subscription] = field(default_factory=list)
    invoices: list[Invoice] = field(default_factory=list)

    @classmethod
    def from_raw(cls, raw: dict) -> "Company":
        """Converts every record, so any broken invariant raises here."""
        return cls([Customer.from_dict(r) for r in raw["customers"]],
                   [Subscription.from_dict(r) for r in raw["subscriptions"]],
                   [Invoice.from_dict(r) for r in raw["invoices"]])

    def active_on(self, day: datetime.date) -> list[Subscription]:
        """The subscriptions that were active on day."""
        return [s for s in self.subscriptions if s.is_active(day)]

    def revenue(self, year: int | None = None) -> Money:
        """Total invoiced, for one year or for all years."""
        return sum([inv.amount for inv in self.invoices
                    if year is None or inv.invoice_date.year == year],
                   start=Money(0))
