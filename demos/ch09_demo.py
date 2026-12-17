"""Chapter 9 demonstrations: Listings 9.1, 9.2, 9.4, 9.6, 9.7, 9.9, 9.11, 9.12,
9.24, 9.25.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch09_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 9.1 ----
def new_table(capacity=4):
    """A Chapter 6-style table: a dict record holding buckets and a count."""
    return {"buckets": [[] for _ in range(capacity)], "size": 0}


def put(table, key, value):
    buckets = table["buckets"]
    buckets[hash(key) % len(buckets)].append((key, value))
    table["size"] += 1


def get(table, key, default=None):
    buckets = table["buckets"]
    for k, v in buckets[hash(key) % len(buckets)]:
        if k == key:
            return v
    return default


table = new_table()
for number in range(1, 7):
    put(table, number, f"C{number:05d}")
print(get(table, 6), table["size"])

# Code elsewhere "makes room" by adding a bucket, without moving
# any pairs.
table["buckets"].append([])
print(get(table, 6), table["size"])
print("still found:", [k for k in range(1, 7) if get(table, k) is not None])


# ---- Listing 9.2 ----
class Plan:
    """A subscription plan with a monthly price in cents."""

    currency = "USD"  # a class attribute, shared by every plan

    def __init__(self, name, price_cents):
        # instance attributes, one set per plan
        self.name = name
        self.price_cents = price_cents

    def with_addon(self, addon_cents):
        """The monthly price with an add-on pack."""
        return self.price_cents + addon_cents

    def describe(self):
        return f"{self.name}: {self.price_cents} cents a month in {self.currency}"


basic = Plan("basic", 2999)
premium = Plan("premium", 7999)
print(basic.describe())
print(premium.with_addon(499), Plan.with_addon(premium, 499))
print(type(basic).__name__, isinstance(basic, Plan), basic is premium)
print(basic.__dict__)
print([name for name in Plan.__dict__ if not name.startswith("__")])


# ---- Listing 9.4 ----
import functools


@functools.total_ordering
class Plan:
    """A subscription plan, compared and ordered by name and price."""

    def __init__(self, name, price_cents):
        self.name = name
        self.price_cents = price_cents

    def __repr__(self):
        # Unambiguous, and evaluable: eval(repr(p)) builds an
        # equal plan.
        return f"Plan({self.name!r}, {self.price_cents!r})"

    def __str__(self):
        dollars, cents = divmod(self.price_cents, 100)
        return f"{self.name} (${dollars}.{cents:02d})"

    def __eq__(self, other):
        if not isinstance(other, Plan):
            return NotImplemented
        return (self.name, self.price_cents) == (other.name, other.price_cents)

    def __hash__(self):
        # Equal plans must have equal hashes, so hash exactly
        # what __eq__ compares.
        return hash((self.name, self.price_cents))

    def __lt__(self, other):
        if not isinstance(other, Plan):
            return NotImplemented
        return (self.price_cents, self.name) < (other.price_cents, other.name)


plans = [Plan("premium", 7999), Plan("basic", 2999), Plan("standard", 5499)]
print(plans)
print(f"cheapest: {min(plans)}; dearest: {max(plans)!r}")
print(sorted(plans)[1], Plan("basic", 2999) == plans[1], plans[0] >= plans[2])
print(len({Plan("basic", 2999), Plan("basic", 2999), Plan("basic", 3499)}))
print(Plan("basic", 2999) == "basic")


# ---- Listing 9.6 ----
from tinykit.data import make_company


class Statement:
    """One customer's invoices, oldest first, behaving like a read-only list."""

    def __init__(self, customer_id, invoices):
        self.customer_id = customer_id
        self._invoices = sorted(invoices, key=lambda inv: inv["invoice_date"])

    def __len__(self):
        return len(self._invoices)

    def __getitem__(self, index):
        # The list does the work, so negative indexes and slices
        # work too.
        return self._invoices[index]

    def __contains__(self, invoice_id):
        return invoice_id in [inv["invoice_id"] for inv in self._invoices]

    def __iter__(self):
        return iter(self._invoices)

    def __repr__(self):
        return f"<Statement {self.customer_id}: {len(self)} invoices>"


company = make_company()
mine = [inv for inv in company["invoices"] if inv["customer_id"] == "C00002"]
statement = Statement("C00002", mine)
print(statement, len(statement), bool(Statement("C99999", [])))
print(statement[0]["invoice_date"], statement[-1]["invoice_date"])
print([inv["invoice_id"] for inv in statement[:3]])
print(statement[0]["invoice_id"] in statement, "I000001" in statement)
print(sum([inv["amount_cents"] for inv in statement]), "cents in all")
print([inv["invoice_id"] for inv in reversed(statement)][:2])


# ---- Listing 9.7 ----
class Minutes:
    """A length of viewing time in whole minutes."""

    def __init__(self, count):
        self.count = count

    def __repr__(self):
        return f"Minutes({self.count})"

    def __eq__(self, other):
        if not isinstance(other, Minutes):
            return NotImplemented
        return self.count == other.count

    # instances can change, so they mustn't be hashed
    __hash__ = None

    def __add__(self, other):
        if not isinstance(other, Minutes):
            # let Python try other.__radd__, then fail
            return NotImplemented
        return Minutes(self.count + other.count)

    def __radd__(self, other):
        # sum() starts from 0, so 0 + Minutes(...) must work.
        if other == 0:
            return self
        return NotImplemented

    def __mul__(self, times):
        if not isinstance(times, int):
            return NotImplemented
        return Minutes(self.count * times)

    __rmul__ = __mul__  # 3 * m means the same as m * 3

    def __bool__(self):
        return self.count != 0


# ---- Listing 9.9 ----
class Plan:
    """A plan whose price is always a non-negative whole number of cents."""

    def __init__(self, name, price_cents):
        self.name = name
        # goes through the setter below
        self.price_cents = price_cents

    @property
    def price_cents(self):
        """The monthly price in cents."""
        return self._price_cents

    @price_cents.setter
    def price_cents(self, value):
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"price must be a non-negative int, not {value!r}")
        self._price_cents = value

    @property
    def yearly_cents(self):
        """A computed attribute: twelve months, with no discount."""
        return 12 * self._price_cents

    def __repr__(self):
        return f"Plan({self.name!r}, {self._price_cents!r})"


# ---- Listing 9.11 ----
from tinykit.data import make_company


class PaymentDelays:
    """Learns how many days each payment method takes to settle an invoice.

    The constructor stores settings only. fit() learns from data, sets
    attributes whose names end in an underscore, and returns self.
    """

    def __init__(self, late_after=14):
        self.late_after = late_after  # a setting, not learned

    def fit(self, invoices, subscriptions):
        method_of = {s["customer_id"]: s["payment_method"] for s in subscriptions}
        days = {}
        for inv in invoices:
            if inv["paid_date"] is not None:
                delay = (inv["paid_date"] - inv["invoice_date"]).days
                days.setdefault(method_of[inv["customer_id"]], []).append(delay)
        self.mean_days_ = {m: sum(d) / len(d) for m, d in sorted(days.items())}
        self.late_share_ = {m: len([x for x in d if x > self.late_after]) / len(d)
                            for m, d in sorted(days.items())}
        self.n_paid_ = sum([len(d) for d in days.values()])
        return self

    def predict(self, method):
        """The expected days to pay for a payment method."""
        try:
            return self.mean_days_[method]
        except AttributeError:
            raise RuntimeError("not fitted yet; call fit() first") from None


company = make_company()
delays = PaymentDelays().fit(company["invoices"], company["subscriptions"])
print(f"learned from {delays.n_paid_:,} paid invoices")
for method, mean in delays.mean_days_.items():
    print(f"{method:<14} mean {mean:5.2f} days, "
          f"late {delays.late_share_[method]:.1%}")
try:
    PaymentDelays().predict("electronic")
except RuntimeError as error:
    print("RuntimeError:", error)


# ---- Listing 9.12 ----
import datetime

from tinykit.data import PLAN_PRICE_CENTS


class Plan:
    """A plan, with several ways to build one."""

    def __init__(self, name, price_cents):
        if not Plan.is_valid_name(name):
            raise ValueError(f"bad plan name {name!r}")
        self.name = name
        self.price_cents = price_cents

    @classmethod
    def from_dict(cls, row):
        """Builds a plan from a dict with keys "name" and "price_cents"."""
        return cls(row["name"], row["price_cents"])

    @classmethod
    def from_rows(cls, prices):
        """Builds a list of plans from a dict of names to prices."""
        return [cls(name, cents) for name, cents in prices.items()]

    @staticmethod
    def is_valid_name(name):
        """True for a lowercase name of letters: no self, no cls needed."""
        return name.isalpha() and name.islower()

    def __repr__(self):
        return f"{type(self).__name__}({self.name!r}, {self.price_cents})"


print(Plan.from_dict({"name": "basic", "price_cents": 2999}))
print(Plan.from_rows(PLAN_PRICE_CENTS))
print(Plan.is_valid_name("Gold!"), Plan("basic", 1).is_valid_name("gold"))
print(datetime.date.fromisoformat("2025-12-31"), dict.fromkeys(["a", "b"], 0))


# ---- Listing 9.24 ----
_MISSING = object()


def find_on_class(cls, name):
    """Searches the classes in the method resolution order, like type does."""
    for klass in cls.__mro__:
        if name in klass.__dict__:
            return klass.__dict__[name]
    return _MISSING


def lookup(obj, name):
    """A model of object.__getattribute__ followed by the __getattr__ fallback."""
    cls = type(obj)
    found = find_on_class(cls, name)
    getter = find_on_class(type(found), "__get__")
    is_data = (find_on_class(type(found), "__set__") is not _MISSING
               or find_on_class(type(found), "__delete__") is not _MISSING)
    if getter is not _MISSING and is_data:
        # 1. data descriptor
        return getter(found, obj, cls)
    instance_dict = getattr(obj, "__dict__", {})
    if name in instance_dict:
        # 2. instance attribute
        return instance_dict[name]
    if getter is not _MISSING:
        # 3. non-data descriptor
        return getter(found, obj, cls)
    if found is not _MISSING:
        # 4. plain class attribute
        return found
    fallback = find_on_class(cls, "__getattr__")
    if fallback is not _MISSING:
        # 5. the last resort
        return fallback(obj, name)
    raise AttributeError(f"{cls.__name__!r} object has no attribute {name!r}")


class Plan:
    currency = "USD"

    def __init__(self, name, price_cents):
        self.name = name
        self._price_cents = price_cents

    @property
    def price_cents(self):
        return self._price_cents

    def describe(self):
        return f"{self.name} at {self.price_cents} cents"

    def __getattr__(self, name):
        return f"<no {name}>"


plan = Plan("basic", 2999)
# loses to the property, a data descriptor
plan.__dict__["price_cents"] = -1
# beats the function, a non-data one
plan.__dict__["describe"] = "shadowed"
for name in ["name", "price_cents", "describe", "currency", "colour"]:
    mine, real = lookup(plan, name), getattr(plan, name)
    print(f"{name:<12} {mine!r:<22} same as getattr: {mine == real}")
del plan.__dict__["describe"]
print(lookup(plan, "describe")(), type(Plan.__dict__["describe"]).__name__,
      type(plan.describe).__name__)


# ---- Listing 9.25 ----
class Positive:
    """A data descriptor: an attribute that must hold a positive int."""

    def __set_name__(self, owner, name):
        # called once, when the class is made
        self.name = name
        self.storage = "_" + name

    def __get__(self, obj, objtype=None):
        if obj is None:
            # looked up on the class itself
            return self
        return getattr(obj, self.storage)

    def __set__(self, obj, value):
        if not isinstance(value, int) or value <= 0:
            raise ValueError(f"{self.name} must be a positive int, not {value!r}")
        setattr(obj, self.storage, value)


class Invoice:
    amount_cents = Positive()
    days_allowed = Positive()

    def __init__(self, amount_cents, days_allowed=30):
        self.amount_cents = amount_cents
        self.days_allowed = days_allowed


bill = Invoice(5499)
print(bill.amount_cents, bill.days_allowed, bill.__dict__)
print(type(Invoice.__dict__["amount_cents"]).__name__, Invoice.amount_cents.storage)
try:
    bill.days_allowed = 0
except ValueError as error:
    print("ValueError:", error)



class Point:
    # no __dict__; x and y become member descriptors
    __slots__ = ("x", "y")

    def __init__(self, x, y):
        self.x, self.y = x, y


print(type(Point.__dict__["x"]).__name__, hasattr(Point(1, 2), "__dict__"))
