"""Chapter 4 demonstrations: Listings 4.3, 4.9, 4.12, 4.15, 4.17, 4.18, 4.19,
4.28, 4.29, 4.30.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch04_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 4.3 ----
def dollars(cents):
    """Formats a nonnegative number of cents as dollars, such as $54.99."""
    return f"${cents // 100:,}.{cents % 100:02d}"


def line_total(monthly_cents, months):
    """Returns the cost of `months` months at `monthly_cents` a month."""
    return monthly_cents * months


def invoice_line(plan, monthly_cents, months):
    """Returns one line of a quote, such as 'standard  12 x $54.99 = $659.88'."""
    total = line_total(monthly_cents, months)
    return f"{plan:<9} {months:>2} x {dollars(monthly_cents)} = {dollars(total)}"


print(invoice_line("basic", 2999, 1))
print(invoice_line("standard", 5499, 12))
print(invoice_line("premium", 7999, 24))


# ---- Listing 4.9 ----
count = 0


def record_charge_global():
    """Counts charges in a module-level variable (hard to test)."""
    global count
    count += 1
    return count


def make_charge_counter():
    """Returns a function that counts its own calls (each counter is separate)."""
    calls = 0

    def record_charge():
        nonlocal calls
        calls += 1
        return calls

    return record_charge


record_charge_global()
record_charge_global()
print("global count:", count)

first = make_charge_counter()
second = make_charge_counter()
first()
first()
print("first:", first(), "second:", second())


# ---- Listing 4.12 ----
import datetime
import time


def charge_with_retry(charge, cents, attempts=3, delay=1.0, sleep=time.sleep):
    """Calls charge(cents), retrying a ConnectionError up to `attempts` times.

    Waits delay, 2 * delay, 4 * delay, ... seconds between tries by calling
    sleep(seconds). Tests pass their own sleep so they don't really wait.
    """
    for attempt in range(attempts):
        try:
            return charge(cents)
        except ConnectionError:
            if attempt == attempts - 1:
                raise
            sleep(delay * 2 ** attempt)


def is_overdue(due, today=datetime.date.today):
    """Returns True if the due date has passed; today() gives the current date."""
    return today() > due


outcomes = ["fail", "fail", "ok"]


def flaky_charge(cents):
    """A stand-in for a payment service that fails twice, then succeeds."""
    if outcomes.pop(0) == "fail":
        raise ConnectionError("payment service unavailable")
    return cents


waits = []
print("charged", charge_with_retry(flaky_charge, 2999, sleep=waits.append))
print("waits requested:", waits)


def fixed_day():
    return datetime.date(2026, 1, 1)


print(is_overdue(datetime.date(2025, 12, 31), today=fixed_day))
print(is_overdue(datetime.date(2026, 1, 1), today=fixed_day))


# ---- Listing 4.15 ----
def notebook_tools(pages):
    """Returns tools that read and write `pages`, a dict of page name to text.

    Every tool shares one checking helper, so no tool can touch a page
    whose name breaks the rules.
    """
    def check(name):
        if not name.isidentifier():
            raise ValueError(f"bad page name {name!r}")
        return name

    def list_pages():
        return ", ".join(pages) or "(no pages)"

    def read_page(name):
        name = check(name)
        if name not in pages:
            raise ValueError(f"no page named {name!r}; use list_pages")
        return pages[name]

    def write_page(name, text):
        pages[check(name)] = text
        return f"wrote {len(text)} characters to {name!r}"

    return {"list_pages": list_pages, "read_page": read_page,
            "write_page": write_page}


store = {"refunds": "Refund within 30 days."}
tools = notebook_tools(store)
print(tools["list_pages"]())
print(tools["write_page"]("outages", "Credit one day per outage."))
print(tools["read_page"]("outages"))
for name in ["../secrets", "missing"]:
    try:
        tools["read_page"](name)
    except ValueError as error:
        print("refused:", error)
print(store)


# ---- Listing 4.17 ----
# exact, by definition
NEWTONS_PER_POUND_FORCE = 4.4482216152605


def small_forces_lbf_s(force_lbf, seconds):
    """Returns a thruster impulse in pound-force seconds (lbf s)."""
    return force_lbf * seconds


def velocity_change_m_per_s(impulse_n_s, mass_kg):
    """Returns the change in velocity, in m/s, from an impulse in N s."""
    return impulse_n_s / mass_kg


def lbf_s_to_n_s(impulse_lbf_s):
    """Converts an impulse from pound-force seconds to newton-seconds."""
    return impulse_lbf_s * NEWTONS_PER_POUND_FORCE


# Made-up numbers: a 0.2 lbf thruster burning for 10 s on a 600
# kg craft.
impulse = small_forces_lbf_s(0.2, 10)
wrong = velocity_change_m_per_s(impulse, 600)
right = velocity_change_m_per_s(lbf_s_to_n_s(impulse), 600)
print(f"unconverted: {wrong:.5f} m/s")
print(f"converted:   {right:.5f} m/s")
print(f"ratio:       {right / wrong:.2f}")


# ---- Listing 4.18 ----
from tinykit.data import make_company


def dollars(cents: int) -> str:
    """Formats a nonnegative number of cents as dollars, such as $54.99."""
    return f"${cents // 100:,}.{cents % 100:02d}"


def find_customer(customers: list[dict], customer_id: str) -> dict:
    """Returns the customer record with this id; raises KeyError if none."""
    for customer in customers:
        if customer["customer_id"] == customer_id:
            return customer
    raise KeyError(f"no customer {customer_id!r}")


def invoices_for(invoices: list[dict], customer_id: str) -> list[dict]:
    """Returns this customer's invoices, in the order given."""
    found = []
    for invoice in invoices:
        if invoice["customer_id"] == customer_id:
            found.append(invoice)
    return found


def summarize(invoices: list[dict]) -> dict[str, int]:
    """Returns counts and totals in cents: billed, paid, and unpaid."""
    summary = {"count": 0, "billed": 0, "paid": 0, "unpaid": 0}
    for invoice in invoices:
        summary["count"] += 1
        summary["billed"] += invoice["amount_cents"]
        if invoice["paid_date"] is None:
            summary["unpaid"] += invoice["amount_cents"]
        else:
            summary["paid"] += invoice["amount_cents"]
    return summary


def statement(company: dict, customer_id: str) -> str:
    """Returns a short account statement for one customer, as text."""
    customer = find_customer(company["customers"], customer_id)
    summary = summarize(invoices_for(company["invoices"], customer_id))
    return (f"{customer['name']} ({customer_id}), since {customer['signup_date']}\n"
            f"  {summary['count']} invoices, billed {dollars(summary['billed'])}, "
            f"paid {dollars(summary['paid'])}, unpaid {dollars(summary['unpaid'])}")


company = make_company()
print(statement(company, "C00080"))


# ---- Listing 4.19 ----
# Checks: each piece on tiny, hand-made data.
assert dollars(5) == "$0.05"
assert dollars(123456) == "$1,234.56"
made_up = [
    {"amount_cents": 2999, "paid_date": "2025-01-02"},
    {"amount_cents": 2999, "paid_date": None},
]
assert summarize(made_up) == {"count": 2, "billed": 5998, "paid": 2999,
                              "unpaid": 2999}
assert summarize([]) == {"count": 0, "billed": 0, "paid": 0, "unpaid": 0}
print("all checks passed")


# ---- Listing 4.28 ----
# Church numerals: the number n is "apply f n times".
ZERO = lambda f: lambda x: x
SUCC = lambda n: lambda f: lambda x: f(n(f)(x))
ADD = lambda m: lambda n: lambda f: lambda x: m(f)(n(f)(x))
MUL = lambda m: lambda n: lambda f: m(n(f))


def to_int(n):
    """Decodes a Church numeral by counting applications of +1 to 0."""
    return n(lambda k: k + 1)(0)


ONE = SUCC(ZERO)
TWO = SUCC(ONE)
THREE = ADD(ONE)(TWO)
print("3 + 2 =", to_int(ADD(THREE)(TWO)))
print("3 * 3 =", to_int(MUL(THREE)(THREE)))


# ---- Listing 4.29 ----
# The Y combinator loops forever under call-by-value, as Python
# evaluates.
Y = lambda f: (lambda x: f(x(x)))(lambda x: f(x(x)))

# The Z combinator delays x(x) behind a lambda, so it is built
# only on demand.
Z = lambda f: (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))

# A factorial with no name for itself: `self` is supplied by the
# combinator.
fact_step = lambda self: lambda n: 1 if n == 0 else n * self(n - 1)

factorial = Z(fact_step)
print("5! =", factorial(5), " 20! =", factorial(20))
try:
    Y(fact_step)
except RecursionError as error:
    print("Y under call-by-value:", type(error).__name__)


# ---- Listing 4.30 ----
def choose_by_value(flag, a, b):
    """Both a and b are evaluated before the call, as Python always does."""
    return a if flag else b


def choose_by_name(flag, a, b):
    """a and b are thunks: functions of no arguments, evaluated on demand."""
    return a() if flag else b()


def expensive(label):
    print("  evaluating", label)
    return label


print("by value:")
print(" ", choose_by_value(True, expensive("a"), expensive("b")))
print("by name:")
print(" ", choose_by_name(True, lambda: expensive("a"), lambda: expensive("b")))


def append_charge(charges):
    charges.append(2999)        # mutates the caller's list
    charges = [0]               # rebinds only the local name
    return charges


mine = [5499]
print(append_charge(mine), mine)
