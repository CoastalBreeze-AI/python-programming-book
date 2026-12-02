"""Chapter 10 lab: Listings 10.30, 10.31, 10.32.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch10_payments_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 10.30 ----
import random

from tinykit.data import make_company
from tinykit.payments import (REGISTRY, EmailNotifier, build_processors,
                              charges_for_month, run_billing)

company = make_company()
charges = charges_for_month(company, 2025, 12)
print(len(charges), "invoices in December 2025")
print("registered:", {name: cls.__name__ for name, cls in REGISTRY.items()})

# the injected sleep records each wait instead of waiting
waits = []
processors = build_processors(REGISTRY, random.Random(10), attempts=3,
                              sleep=waits.append)
notifier = EmailNotifier()
summary = run_billing(charges, processors, notifier)

cents = summary.charged_cents
print(f"charged {summary.charged}, ${cents // 100:,}.{cents % 100:02d}")
print(f"declined {summary.declined}, gave up {summary.gave_up}, "
      f"unsupported {summary.unsupported}")
print(f"retries {summary.retries}, waits {sorted(set(waits))}, "
      f"total wait {sum(waits)} s")
print("by method:", dict(summary.by_method.most_common()))
for invoice_id, reason in summary.failures[:3]:
    print("  failed", reason)
print(len(notifier.outbox), "emails; first:", notifier.outbox[0])


# ---- Listing 10.31 ----
import random

from tinykit.data import make_company
from tinykit.payments import (REGISTRY, EmailNotifier, TransientPaymentError,
                              build_processors, charges_for_month, run_billing)

charges = charges_for_month(make_company(), 2025, 12)
waits = []
processors = build_processors(REGISTRY, random.Random(10), sleep=waits.append)
# Simulate a bad night at the card gateway: 60 percent of card
# attempts time out.
processors["credit_card"].inner.set_params(transient_rate=0.6)
print(processors["credit_card"].inner.get_params()["transient_rate"],
      processors["electronic"].inner.get_params()["transient_rate"])

summary = run_billing(charges, processors, EmailNotifier())
print(f"charged {summary.charged}, declined {summary.declined}, "
      f"gave up {summary.gave_up}, retries {summary.retries}")
print("by method:", dict(summary.by_method.most_common()))
print("waits:", {w: waits.count(w) for w in sorted(set(waits))})

card = processors["credit_card"]
try:
    card.charge("I999999", 5499)
except TransientPaymentError as error:
    print(f"{type(error).__name__}: {error} {error.__notes__}")


# ---- Listing 10.32 ----
import random

from tinykit.payments import (CheckProcessor, PaymentProcessor, Receipt,
                              TransientPaymentError, run_billing, with_retries)


class Flaky(PaymentProcessor):
    """A fake: times out on the first try for each invoice, then succeeds."""

    method = "credit_card"

    def __init__(self):
        self.seen = set()

    def charge(self, invoice_id: str, cents: int) -> Receipt:
        self.check_amount(cents)
        if invoice_id not in self.seen:
            self.seen.add(invoice_id)
            raise TransientPaymentError(f"{invoice_id}: timed out (fake)")
        return Receipt(invoice_id, cents, self.method, "FAKE-1")


class PrintNotifier:
    """Satisfies the Notifier protocol without importing or inheriting it."""

    def send(self, customer_id: str, message: str) -> None:
        print(f"  to {customer_id}: {message}")


waits = []
processors = {
    "credit_card": with_retries(Flaky(), attempts=3, sleep=waits.append),
    "mailed_check": with_retries(CheckProcessor(random.Random(0), permanent_rate=1.0),
                                 sleep=waits.append),
}
charges = [
    {"invoice_id": "T1", "customer_id": "C1", "amount_cents": 5499,
     "payment_method": "credit_card"},
    {"invoice_id": "T2", "customer_id": "C2", "amount_cents": 2999,
     "payment_method": "mailed_check"},
    {"invoice_id": "T3", "customer_id": "C3", "amount_cents": 7999,
     "payment_method": "gift_card"},
]
summary = run_billing(charges, processors, PrintNotifier())
print(summary)
print("waits:", waits)
