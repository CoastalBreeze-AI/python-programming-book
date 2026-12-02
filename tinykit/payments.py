"""Payment processors and notifiers behind small interfaces (Chapter 10).

Every processor has one method, charge(invoice_id, cents), which returns a
Receipt or raises a PaymentError. Failures are simulated with a
random.Random passed in, so a billing run is reproducible, and retries take
an injected sleep function, so tests run instantly.
"""
import abc
import copy
import inspect
import random
import time
from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Protocol


class PaymentError(Exception):
    """A charge failed."""


class TransientPaymentError(PaymentError):
    """A temporary failure, such as a timeout, that may succeed if retried."""


class PermanentPaymentError(PaymentError):
    """A failure that retrying won't fix, such as a declined card."""


@dataclass(frozen=True)
class Receipt:
    """Proof that an invoice was charged."""

    invoice_id: str
    cents: int
    method: str
    reference: str
    attempts: int = 1


class Configurable:
    """A mixin that reads constructor arguments back, as tinyml's Estimator does.

    A subclass must store each constructor argument, unchanged, in an
    attribute of the same name. Checks on the values belong in the methods
    that use them, so that set_params can't skip them.
    """

    def get_params(self) -> dict[str, object]:
        """Returns the constructor arguments by name."""
        params = inspect.signature(type(self).__init__).parameters.values()
        return {p.name: getattr(self, p.name) for p in params
                if p.name != "self"
                and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)}

    def set_params(self, **params: object) -> "Configurable":
        """Changes constructor arguments by name and returns self."""
        valid = self.get_params()
        for name, value in params.items():
            if name not in valid:
                raise ValueError(f"{type(self).__name__} has no parameter '{name}'")
            setattr(self, name, value)
        return self

    def __repr__(self) -> str:
        args = ", ".join([f"{k}={v!r}" for k, v in self.get_params().items()])
        return f"{type(self).__name__}({args})"


def clone(obj: Configurable) -> Configurable:
    """Returns a new object built from deep copies of obj's constructor arguments."""
    params = {k: copy.deepcopy(v) for k, v in obj.get_params().items()}
    return type(obj)(**params)


class PaymentProcessor(Configurable, abc.ABC):
    """The interface every processor implements.

    charge() accepts any invoice id and any positive int number of cents.
    It returns a Receipt for exactly that invoice and amount, or raises a
    TransientPaymentError or a PermanentPaymentError. A subclass may not
    demand more of its callers, or promise less, than this.
    """

    # the payment-method name, such as "credit_card"
    method: str = ""

    @abc.abstractmethod
    def charge(self, invoice_id: str, cents: int) -> Receipt:
        """Charges cents for invoice_id and returns a Receipt."""

    def check_amount(self, cents: int) -> None:
        """Raises TypeError or ValueError unless cents is a positive int."""
        if isinstance(cents, bool) or not isinstance(cents, int):
            raise TypeError(f"cents must be an int, not {type(cents).__name__}")
        if cents <= 0:
            raise ValueError(f"cents must be positive, got {cents}")


REGISTRY: dict[str, type[PaymentProcessor]] = {}


def register(cls: type[PaymentProcessor]) -> type[PaymentProcessor]:
    """Adds a processor class to REGISTRY under its method name and returns it.

    Used as @register above a class statement.
    """
    if not cls.method:
        raise ValueError(f"{cls.__name__} has no method name")
    if cls.method in REGISTRY:
        raise ValueError(f"method {cls.method!r} is already registered")
    REGISTRY[cls.method] = cls
    return cls


class SimulatedProcessor(PaymentProcessor):
    """A processor whose failures are drawn from a random.Random passed in.

    Each charge draws one number u from rng. If u < permanent_rate the charge
    is declined; if u < permanent_rate + transient_rate it times out.
    """

    prefix = "SIM"
    declined = "declined"
    timeout = "timed out"

    def __init__(self, rng: random.Random, transient_rate: float = 0.0,
                 permanent_rate: float = 0.0):
        self.rng = rng
        self.transient_rate = transient_rate
        self.permanent_rate = permanent_rate
        self._issued = 0

    def charge(self, invoice_id: str, cents: int) -> Receipt:
        """Charges cents for invoice_id, failing at the simulated rates."""
        self.check_amount(cents)
        u = self.rng.random()
        if u < self.permanent_rate:
            raise PermanentPaymentError(f"{invoice_id}: {self.declined}")
        if u < self.permanent_rate + self.transient_rate:
            raise TransientPaymentError(f"{invoice_id}: {self.timeout}")
        self._issued += 1
        reference = f"{self.prefix}-{self._issued:05d}"
        return Receipt(invoice_id, cents, self.method, reference)


@register
class CardProcessor(SimulatedProcessor):
    """Credit cards: occasional gateway timeouts and declined cards."""

    method = "credit_card"
    prefix = "CARD"
    declined = "card declined"
    timeout = "card gateway timed out"

    def __init__(self, rng: random.Random, transient_rate: float = 0.08,
                 permanent_rate: float = 0.02):
        super().__init__(rng, transient_rate, permanent_rate)


@register
class ElectronicProcessor(CardProcessor):
    """Electronic wallets, which run on the card network."""

    method = "electronic"
    prefix = "EW"
    declined = "wallet payment declined"


@register
class BankTransferProcessor(SimulatedProcessor):
    """Bank transfers: rare timeouts, and accounts that have been closed."""

    method = "bank_transfer"
    prefix = "ACH"
    declined = "bank account closed"
    timeout = "bank network timed out"

    def __init__(self, rng: random.Random, transient_rate: float = 0.03,
                 permanent_rate: float = 0.01):
        super().__init__(rng, transient_rate, permanent_rate)


@register
class CheckProcessor(SimulatedProcessor):
    """Mailed checks: nothing to time out, but some checks bounce."""

    method = "mailed_check"
    prefix = "CHK"
    declined = "check returned unpaid"

    def __init__(self, rng: random.Random, permanent_rate: float = 0.03):
        super().__init__(rng, 0.0, permanent_rate)


class RetryingProcessor(PaymentProcessor):
    """Wraps a processor and retries its transient failures with backoff.

    The wait before retry k (k = 1, 2, ...) is base_delay * 2 ** (k - 1)
    seconds, capped at max_delay. Permanent failures are never retried.
    sleep is injected so that tests can record the waits instead of waiting.
    """

    def __init__(self, inner: PaymentProcessor, attempts: int = 3,
                 base_delay: float = 0.5, max_delay: float = 8.0,
                 sleep=time.sleep):
        self.inner = inner
        self.attempts = attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.sleep = sleep
        self.retries = 0  # a running count, for reports

    @property
    def method(self) -> str:
        """The wrapped processor's method name."""
        return self.inner.method

    def delay(self, retry: int) -> float:
        """Returns the wait in seconds before retry number retry (from 1)."""
        return min(self.max_delay, self.base_delay * 2 ** (retry - 1))

    def charge(self, invoice_id: str, cents: int) -> Receipt:
        """Charges through the wrapped processor, retrying transient errors."""
        if self.attempts < 1:
            raise ValueError(f"attempts must be at least 1, got {self.attempts}")
        for attempt in range(1, self.attempts + 1):
            try:
                receipt = self.inner.charge(invoice_id, cents)
            except TransientPaymentError as error:
                if attempt == self.attempts:
                    error.add_note(f"gave up after {attempt} attempts")
                    raise
                self.retries += 1
                self.sleep(self.delay(attempt))
            else:
                return replace(receipt, attempts=attempt)
        raise AssertionError("unreachable")


def with_retries(processor: PaymentProcessor, attempts: int = 3,
                 sleep=time.sleep) -> RetryingProcessor:
    """Returns processor wrapped so that transient failures are retried."""
    return RetryingProcessor(processor, attempts, sleep=sleep)


class Notifier(Protocol):
    """Anything with a send(customer_id, message) method."""

    def send(self, customer_id: str, message: str) -> None:
        """Delivers message to the customer."""
        ...


class EmailNotifier:
    """Records emails in a list instead of sending them.

    It doesn't inherit from Notifier; it matches it by having send().
    """

    def __init__(self) -> None:
        self.outbox: list[tuple[str, str]] = []

    def send(self, customer_id: str, message: str) -> None:
        """Appends (customer_id, message) to the outbox."""
        self.outbox.append((customer_id, message))


@dataclass
class BillingSummary:
    """What a billing run did."""

    charged: int = 0
    charged_cents: int = 0
    declined: int = 0
    gave_up: int = 0
    unsupported: int = 0
    retries: int = 0
    by_method: Counter = field(default_factory=Counter)
    failures: list[tuple[str, str]] = field(default_factory=list)


def _dollars(cents: int) -> str:
    """Formats cents as dollars, like Chapter 2's format_money (repeated here)."""
    return f"${cents // 100:,}.{cents % 100:02d}"


def charges_for_month(company: dict, year: int, month: int) -> list[dict]:
    """Returns the month's invoices, each with its customer's payment method."""
    methods = {s["customer_id"]: s["payment_method"]
               for s in company["subscriptions"]}
    return [{"invoice_id": inv["invoice_id"],
             "customer_id": inv["customer_id"],
             "amount_cents": inv["amount_cents"],
             "payment_method": methods[inv["customer_id"]]}
            for inv in company["invoices"]
            if inv["invoice_date"].year == year
            and inv["invoice_date"].month == month]


def build_processors(registry: dict[str, type[PaymentProcessor]],
                     rng: random.Random, attempts: int = 3,
                     sleep=time.sleep) -> dict[str, PaymentProcessor]:
    """Makes one retrying processor per registered method, sharing rng."""
    return {name: with_retries(cls(rng), attempts, sleep)
            for name, cls in registry.items()}


def run_billing(charges: list[dict], processors: dict[str, PaymentProcessor],
                notifier: Notifier) -> BillingSummary:
    """Charges each invoice with the processor for its payment method.

    Customers whose charge fails are notified. Nothing here names a concrete
    processor or notifier class, so new ones need no change to this function.
    """
    summary = BillingSummary()
    for item in charges:
        invoice_id, cents = item["invoice_id"], item["amount_cents"]
        processor = processors.get(item["payment_method"])
        if processor is None:
            summary.unsupported += 1
            summary.failures.append((invoice_id, "no processor for "
                                     f"{item['payment_method']!r}"))
            continue
        try:
            receipt = processor.charge(invoice_id, cents)
        except PaymentError as error:
            if isinstance(error, TransientPaymentError):
                summary.gave_up += 1
            else:
                summary.declined += 1
            summary.failures.append((invoice_id, str(error)))
            notifier.send(item["customer_id"],
                          f"We couldn't collect {_dollars(cents)} for "
                          f"{invoice_id}. Please update your payment details.")
        else:
            summary.charged += 1
            summary.charged_cents += receipt.cents
            summary.by_method[receipt.method] += 1
    summary.retries = sum([p.retries for p in processors.values()
                           if isinstance(p, RetryingProcessor)])
    return summary
