"""Chapter 10 demonstrations: Listings 10.1, 10.4, 10.5, 10.6, 10.7, 10.10,
10.13, 10.14, 10.15, 10.16, 10.17, 10.18, 10.19, 10.20, 10.21, 10.33.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch10_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 10.1 ----
class LineItem:
    """One line on an invoice: a description and an amount in cents."""

    def __init__(self, description: str, cents: int):
        self.description = description
        self.cents = cents

    def total(self) -> int:
        return self.cents

    def describe(self) -> str:
        return f"{self.description:<24}{self.total():>8}"


class DiscountedItem(LineItem):
    """A line item with a percentage discount."""

    def __init__(self, description: str, cents: int, percent: int):
        # let LineItem set its attributes
        super().__init__(description, cents)
        self.percent = percent

    def total(self) -> int:
        return self.cents - self.cents * self.percent // 100


class TaxedItem(LineItem):
    """A line item with sales tax added to whatever the base total is."""

    def __init__(self, description: str, cents: int, rate_percent: int):
        super().__init__(description, cents)
        self.rate_percent = rate_percent

    def total(self) -> int:
        base = super().total()
        return base + round(base * self.rate_percent / 100)


items = [LineItem("Standard plan", 5499),
         DiscountedItem("Premium plan, 20% off", 7999, 20),
         TaxedItem("4K add-on, 8% tax", 499, 8)]
for item in items:
    print(item.describe())
print("invoice total", sum(item.total() for item in items))


# ---- Listing 10.4 ----
class Base:
    def setup(self):
        print("Base.setup")


class Audited(Base):
    def setup(self):
        print("Audited.setup")
        super().setup()


class Cached(Base):
    def setup(self):
        print("Cached.setup")
        super().setup()


class Service(Audited, Cached):
    def setup(self):
        print("Service.setup")
        super().setup()


Service().setup()
print([cls.__name__ for cls in Service.__mro__])


# ---- Listing 10.5 ----
class AsDictMixin:
    """Adds as_dict() to any class whose state lives in its attributes."""

    def as_dict(self) -> dict:
        return {k: v for k, v in vars(self).items() if not k.startswith("_")}


class Named:
    def __init__(self, *, name: str, **rest):
        super().__init__(**rest)  # pass the rest along the MRO
        self.name = name


class Priced:
    def __init__(self, *, cents: int, **rest):
        super().__init__(**rest)
        self.cents = cents


class Plan(AsDictMixin, Named, Priced):
    def __init__(self, *, tier: int, **rest):
        super().__init__(**rest)
        self.tier = tier
        self._cache = {}


plan = Plan(name="premium", cents=7999, tier=3)
print(plan.as_dict())
print([cls.__name__ for cls in Plan.__mro__])


# ---- Listing 10.6 ----
class Columns(dict):
    """A dict of column name -> list, where every list has the same length."""

    def __setitem__(self, name, values):
        values = list(values)
        others = [v for n, v in self.items() if n != name]
        if others and len(values) != len(others[0]):
            raise ValueError(f"column {name!r} has {len(values)} rows, "
                             f"but the table has {len(others[0])}")
        super().__setitem__(name, values)


t = Columns()
t["invoice_id"] = ["I1", "I2", "I3"]
t["cents"] = [5499, 2999, 7999]
try:
    t["method"] = ["card", "check"]
except ValueError as error:
    print("refused:", error)

# dict.update skips __setitem__
t.update(method=["card"])
t.setdefault("region", [])             # so does setdefault
# and so does the constructor
u = Columns({"a": [1, 2], "b": [3]})
print({name: len(values) for name, values in t.items()})
print({name: len(values) for name, values in u.items()})


# ---- Listing 10.7 ----
from collections import UserDict


class Columns(UserDict):
    """The same check, built on UserDict, whose methods use __setitem__ (except |=)."""

    def __setitem__(self, name, values):
        values = list(values)
        others = [v for n, v in self.data.items() if n != name]
        if others and len(values) != len(others[0]):
            raise ValueError(f"column {name!r} has {len(values)} rows, "
                             f"but the table has {len(others[0])}")
        self.data[name] = values


t = Columns(invoice_id=["I1", "I2", "I3"], cents=[5499, 2999, 7999])
for attempt in (lambda: t.update(method=["card"]),
                lambda: t.setdefault("region", []),
                lambda: Columns({"a": [1, 2], "b": [3]})):
    try:
        attempt()
    except ValueError as error:
        print("refused:", error)
print(isinstance(t, dict), len(t), sorted(t))


# ---- Listing 10.10 ----
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """Anything that can say what time it is, in seconds."""

    def now(self) -> float: ...


class FixedClock:
    """A clock for tests. It never inherits from Clock."""

    def __init__(self, t: float):
        self.t = t

    def now(self) -> float:
        return self.t


class Liar:
    now = "noon"  # an attribute named now, but not a method


def seconds_since(start: float, clock: Clock) -> float:
    return clock.now() - start


print(seconds_since(100.0, FixedClock(160.5)))
print(isinstance(FixedClock(0), Clock), Clock in type(FixedClock(0)).__mro__)
print(isinstance(Liar(), Clock), isinstance("noon", Clock))
try:
    seconds_since(100.0, Liar())
except TypeError as error:
    print("TypeError:", error)


# ---- Listing 10.13 ----
import copy
import inspect


class Params:
    """get_params, set_params, and clone, read from the constructor's signature."""

    def get_params(self) -> dict:
        signature = inspect.signature(type(self).__init__)
        return {p.name: getattr(self, p.name)
                for p in signature.parameters.values()
                if p.name != "self" and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)}

    def set_params(self, **params):
        for name, value in params.items():
            if name not in self.get_params():
                raise ValueError(f"{type(self).__name__} has no parameter '{name}'")
            setattr(self, name, value)
        return self

    def __repr__(self) -> str:
        args = ", ".join([f"{k}={v!r}" for k, v in self.get_params().items()])
        return f"{type(self).__name__}({args})"


def clone(obj):
    """A new, independent object built from deep copies of obj's parameters."""
    return type(obj)(**{k: copy.deepcopy(v) for k, v in obj.get_params().items()})


class LateFee(Params):
    def __init__(self, cents=500, grace_days=5, waived_for=()):
        self.cents = cents
        self.grace_days = grace_days
        # stored unchanged, as get_params needs
        self.waived_for = waived_for
        self.charged_ = 0  # set by use, so not a parameter


for p in inspect.signature(LateFee.__init__).parameters.values():
    print(f"{p.name:<11} {p.kind.name:<22} default={p.default!r}")
fee = LateFee(cents=750, waived_for=["C00042"])
twin = clone(fee).set_params(grace_days=10)
twin.waived_for.append("C00077")
print(fee)
print(twin)
try:
    fee.set_params(rate=0.05)
except ValueError as error:
    print("ValueError:", error)


# ---- Listing 10.14 ----
class Exporter:
    """Every subclass with a format name registers itself in Exporter.formats."""

    formats: dict[str, type] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        # only the class's own name
        name = cls.__dict__.get("format_name")
        if name is not None:
            Exporter.formats[name] = cls


class CsvExporter(Exporter):
    format_name = "csv"


class JsonLinesExporter(Exporter):
    format_name = "jsonl"


# inherits format_name; registers nothing
class QuotedCsvExporter(CsvExporter):
    pass


print(Exporter.formats)
print(Exporter.formats["jsonl"]().__class__.__name__)


# ---- Listing 10.15 ----
class Prorate:
    """Charges only for the days of the period that were used."""

    def __init__(self, days_used: int, days_in_period: int):
        self.days_used = days_used
        self.days_in_period = days_in_period

    def apply(self, cents: int) -> int:
        return cents * self.days_used // self.days_in_period


class PercentOff:
    def __init__(self, percent: int):
        self.percent = percent

    def apply(self, cents: int) -> int:
        return cents - cents * self.percent // 100


class AddTax:
    def __init__(self, rate_percent: int):
        self.rate_percent = rate_percent

    def apply(self, cents: int) -> int:
        return cents + round(cents * self.rate_percent / 100)


class Adjustments:
    """A pipeline: named steps applied in order. It has steps; it is not one."""

    def __init__(self, steps: list[tuple[str, object]]):
        self.steps = steps

    def apply(self, cents: int, trace: bool = False) -> int:
        for name, step in self.steps:
            cents = step.apply(cents)
            if trace:
                print(f"  after {name:<9}{cents:>6}")
        return cents

    def __getitem__(self, name: str):
        return dict(self.steps)[name]


bill = Adjustments([("prorate", Prorate(days_used=12, days_in_period=31)),
                    ("promo", PercentOff(20)),
                    ("tax", AddTax(8))])
print("premium plan, 7999 cents")
bill.apply(7999, trace=True)
# reach a step by name and change it
bill["promo"].percent = 50
print("with 50% off:", bill.apply(7999))
print("is a step itself:", Adjustments([("whole", bill)]).apply(7999))


# ---- Listing 10.16 ----
import copy


class Outbox:
    """Collects messages instead of sending them."""

    def __init__(self):
        self.sent = []
        self.sender = "billing@example.com"

    def send(self, customer_id: str, message: str) -> None:
        self.sent.append((customer_id, message))


class Throttled:
    """Wraps a notifier and drops messages beyond a limit per customer."""

    def __init__(self, inner, limit: int):
        self.inner = inner
        self.limit = limit
        self.counts = {}

    def send(self, customer_id: str, message: str) -> None:
        self.counts[customer_id] = self.counts.get(customer_id, 0) + 1
        if self.counts[customer_id] <= self.limit:
            self.inner.send(customer_id, message)

    def __getattr__(self, name):
        # Called only when normal lookup fails. Refusing "inner"
        # itself stops
        # an endless loop when inner hasn't been set yet, as
        # during copying.
        if name == "inner":
            raise AttributeError(name)
        return getattr(self.inner, name)


notifier = Throttled(Outbox(), limit=2)
for n in range(4):
    notifier.send("C00042", f"reminder {n + 1}")
# not Throttled's attribute: forwarded to Outbox
print(notifier.sent)
print(notifier.sender)
print(copy.deepcopy(notifier).counts)


# ---- Listing 10.17 ----
class Discount:
    """apply(cents) accepts any cents >= 0 and returns a price in 0..cents."""

    def apply(self, cents: int) -> int:
        return cents


class PercentOff(Discount):
    def __init__(self, percent: int):
        self.percent = percent

    def apply(self, cents: int) -> int:
        return cents - cents * self.percent // 100


class MinimumOrder(Discount):
    """Takes 500 cents off, but only for orders of at least 2000 cents."""

    def apply(self, cents: int) -> int:
        if cents < 2000:
            # a stronger precondition
            raise ValueError("order too small")
        return cents - 500


class Surcharge(Discount):
    """A 'discount' that adds a 99-cent fee."""

    def apply(self, cents: int) -> int:
        return cents + 99  # a weaker postcondition


def contract_violations(discount: Discount, amounts=(0, 1, 499, 1999, 2000, 7999)):
    """Checks the base class's promise on sample amounts; returns the failures."""
    problems = []
    for cents in amounts:
        try:
            price = discount.apply(cents)
        except Exception as error:
            problems.append(f"apply({cents}) raised {type(error).__name__}")
            continue
        if not 0 <= price <= cents:
            problems.append(f"apply({cents}) returned {price}")
    return problems


for d in [Discount(), PercentOff(20), MinimumOrder(), Surcharge()]:
    problems = contract_violations(d)
    print(f"{type(d).__name__:<13}", "ok" if not problems else "; ".join(problems[:3]))


# ---- Listing 10.18 ----
import datetime
import random


def overdue(invoices: list[dict], today: datetime.date, grace_days: int = 5):
    """Returns unpaid invoices more than grace_days old on the given day."""
    return [inv["invoice_id"] for inv in invoices
            if inv["paid_date"] is None
            and (today - inv["invoice_date"]).days > grace_days]


day = datetime.date
invoices = [
    {"invoice_id": "I1", "invoice_date": day(2025, 12, 1), "paid_date": None},
    {"invoice_id": "I2", "invoice_date": day(2025, 12, 20), "paid_date": None},
    {"invoice_id": "I3", "invoice_date": day(2025, 12, 2),
     "paid_date": day(2025, 12, 2)},
]
print(overdue(invoices, today=day(2025, 12, 24)))
print(overdue(invoices, today=day(2026, 1, 31)))
# the caller owns the random source, and its seed
rng = random.Random(1)
print(rng.sample(["I1", "I2", "I3"], 2), random.Random(1).sample(["I1", "I2", "I3"], 2))


# ---- Listing 10.19 ----
def flat_fee(cents: int, days_late: int) -> int:
    return 500 if days_late > 0 else 0


def daily_fee(cents: int, days_late: int) -> int:
    # 25 cents a day, at most 10%
    return min(cents // 10, 25 * days_late)


def no_fee(cents: int, days_late: int) -> int:
    return 0


def late_fees(bills: list[tuple[int, int]], policy) -> list[int]:
    """Applies one late-fee policy, a function, to (cents, days_late) pairs."""
    return [policy(cents, days) for cents, days in bills]


bills = [(5499, 0), (5499, 3), (7999, 40)]
for policy in (flat_fee, daily_fee, no_fee):
    print(f"{policy.__name__:<10}", late_fees(bills, policy))


# ---- Listing 10.20 ----
class OldGateway:
    """A vendor's client with its own conventions: dollars as text, status codes."""

    def post_payment(self, amount: str, memo: str) -> dict:
        if memo.endswith("7"):
            # pretend the server is busy
            return {"code": 503, "memo": memo}
        return {"code": 200, "memo": memo, "txn": "TX-" + memo}


class GatewayBusy(Exception):
    """The gateway asked us to try again later."""


class GatewayAdapter:
    """Gives OldGateway the charge(invoice_id, cents) interface the rest expects."""

    def __init__(self, gateway: OldGateway):
        self.gateway = gateway

    def charge(self, invoice_id: str, cents: int) -> str:
        reply = self.gateway.post_payment(f"{cents // 100}.{cents % 100:02d}",
                                          invoice_id)
        if reply["code"] == 503:
            raise GatewayBusy(f"{invoice_id}: try again later")
        return reply["txn"]


processor = GatewayAdapter(OldGateway())
for invoice_id in ["I029001", "I029007"]:
    try:
        print(processor.charge(invoice_id, 5499))
    except GatewayBusy as error:
        print("GatewayBusy:", error)


# ---- Listing 10.21 ----
class Events:
    """Observers subscribe with a callback; publish() calls each one in order."""

    def __init__(self):
        self.subscribers = {}

    def subscribe(self, topic: str, callback) -> None:
        self.subscribers.setdefault(topic, []).append(callback)

    def publish(self, topic: str, **details) -> None:
        for callback in self.subscribers.get(topic, []):
            callback(**details)


declines = []
events = Events()
events.subscribe("declined", lambda **d: declines.append(d["invoice_id"]))
events.subscribe("declined", lambda **d: print("email", d["customer_id"]))
events.subscribe("charged", lambda **d: print("ledger +", d["cents"]))

events.publish("charged", invoice_id="I1", customer_id="C00001", cents=5499)
events.publish("declined", invoice_id="I2", customer_id="C00002", cents=2999)
# nobody listens; nothing happens
events.publish("refunded", invoice_id="I3")
print(declines)


# ---- Listing 10.33 ----
def merge(sequences: list[list[type]]) -> list[type]:
    """The C3 merge: repeatedly take the first head that is in no other tail."""
    sequences = [list(s) for s in sequences if s]
    result = []
    while sequences:
        for seq in sequences:
            head = seq[0]
            if not any(head in other[1:] for other in sequences):
                break
        else:
            heads = ", ".join(s[0].__name__ for s in sequences)
            raise TypeError(f"no consistent order; stuck at heads {heads}")
        result.append(head)
        sequences = [[c for c in s if c is not head] for s in sequences]
        sequences = [s for s in sequences if s]
    return result


def linearize(classes: list[type]) -> dict[type, list[type]]:
    """L[C] = C + merge(L[B1], ..., L[Bn], [B1, ..., Bn]) for each class.

    classes must list every base before its subclasses, as definitions do.
    """
    table = {object: [object]}
    for cls in classes:
        bases = list(cls.__bases__)
        table[cls] = [cls] + merge([table[b] for b in bases] + [bases])
    return table


# Simionato's example hierarchy. Each base is defined before its
# subclasses.
class F: pass
class E: pass
class D: pass
class C(D, F): pass
class B(D, E): pass
class A(B, C): pass

table = linearize([F, E, D, C, B, A])
for cls in (A, B, C):
    names = [k.__name__ for k in table[cls]]
    print(cls.__name__, names, table[cls] == list(cls.__mro__))

class X: pass
class Y: pass
class P(X, Y): pass
class Q(Y, X): pass

table = linearize([X, Y, P, Q])
try:
    # what class Z(P, Q) would need
    merge([table[P], table[Q], [P, Q]])
except TypeError as error:
    print("ours:  ", error)
try:
    class Z(P, Q): pass
except TypeError as error:
    print("Python:", error)
