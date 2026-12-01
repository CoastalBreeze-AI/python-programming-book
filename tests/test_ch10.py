"""Tests for tinykit/payments.py (Chapter 10)."""
import random
import unittest

from tinykit.payments import (REGISTRY, BankTransferProcessor, CardProcessor,
                              CheckProcessor, ElectronicProcessor, EmailNotifier,
                              PaymentError, PaymentProcessor,
                              PermanentPaymentError, Receipt, RetryingProcessor,
                              SimulatedProcessor, TransientPaymentError,
                              build_processors, charges_for_month, clone,
                              register, run_billing, with_retries)


class Scripted(PaymentProcessor):
    """A fake processor that raises or succeeds according to a script."""

    method = "fake"

    def __init__(self, script):
        self.script = script
        self.calls = 0

    def charge(self, invoice_id, cents):
        self.check_amount(cents)
        outcome = self.script[self.calls]
        self.calls += 1
        if isinstance(outcome, Exception):
            raise outcome
        return Receipt(invoice_id, cents, self.method, f"F-{self.calls}")


def charge(invoice_id, cents, method="fake", customer_id="C00001"):
    return {"invoice_id": invoice_id, "customer_id": customer_id,
            "amount_cents": cents, "payment_method": method}


class TestHierarchy(unittest.TestCase):
    def test_errors_form_a_hierarchy(self):
        self.assertTrue(issubclass(TransientPaymentError, PaymentError))
        self.assertTrue(issubclass(PermanentPaymentError, PaymentError))
        self.assertFalse(issubclass(TransientPaymentError, PermanentPaymentError))

    def test_abstract_processor_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            PaymentProcessor()

    def test_registry_holds_every_method(self):
        self.assertEqual(set(REGISTRY), {"credit_card", "electronic",
                                         "bank_transfer", "mailed_check"})
        self.assertIs(REGISTRY["electronic"], ElectronicProcessor)
        for cls in REGISTRY.values():
            self.assertTrue(issubclass(cls, PaymentProcessor))

    def test_register_refuses_duplicates_and_blank_names(self):
        class Again(CardProcessor):
            pass  # inherits method = "credit_card"

        class Blank(SimulatedProcessor):
            pass

        with self.assertRaises(ValueError):
            register(Again)
        with self.assertRaises(ValueError):
            register(Blank)

    def test_electronic_inherits_card_defaults(self):
        p = ElectronicProcessor(random.Random(0))
        self.assertEqual(p.get_params()["transient_rate"], 0.08)
        self.assertEqual(ElectronicProcessor.__mro__[1], CardProcessor)


class TestProcessors(unittest.TestCase):
    def test_same_seed_same_outcomes(self):
        def outcomes(seed):
            p = CardProcessor(random.Random(seed), transient_rate=0.3,
                              permanent_rate=0.2)
            result = []
            for i in range(50):
                try:
                    result.append(p.charge(f"I{i}", 100).reference)
                except PaymentError as error:
                    result.append(type(error).__name__)
            return result
        self.assertEqual(outcomes(4), outcomes(4))
        self.assertIn("TransientPaymentError", outcomes(4))
        self.assertIn("PermanentPaymentError", outcomes(4))

    def test_receipt_matches_request(self):
        r = BankTransferProcessor(random.Random(0), 0.0, 0.0).charge("I9", 2999)
        self.assertEqual((r.invoice_id, r.cents, r.method, r.reference),
                         ("I9", 2999, "bank_transfer", "ACH-00001"))

    def test_check_never_times_out(self):
        p = CheckProcessor(random.Random(1), permanent_rate=0.5)
        for i in range(200):
            try:
                p.charge(f"I{i}", 500)
            except TransientPaymentError:
                self.fail("a check should never time out")
            except PermanentPaymentError:
                pass

    def test_amount_precondition(self):
        p = CardProcessor(random.Random(0))
        for bad in (0, -5):
            with self.assertRaises(ValueError):
                p.charge("I1", bad)
        for bad in (12.5, True, "100"):
            with self.assertRaises(TypeError):
                p.charge("I1", bad)


class TestParams(unittest.TestCase):
    def test_get_and_set_params(self):
        rng = random.Random(0)
        p = CheckProcessor(rng)
        self.assertEqual(p.get_params(), {"rng": rng, "permanent_rate": 0.03})
        self.assertIs(p.set_params(permanent_rate=0.5), p)
        self.assertEqual(p.permanent_rate, 0.5)
        with self.assertRaises(ValueError):
            p.set_params(transient_rate=0.1)

    def test_clone_is_independent_with_same_stream(self):
        p = CardProcessor(random.Random(7), transient_rate=0.5)
        q = clone(p)
        self.assertIsNot(q, p)
        self.assertIsNot(q.rng, p.rng)
        self.assertEqual(q.get_params()["transient_rate"], 0.5)
        self.assertEqual(p.rng.random(), q.rng.random())

    def test_repr_names_class(self):
        r = with_retries(Scripted([]), attempts=2)
        self.assertTrue(repr(r).startswith("RetryingProcessor(inner=Scripted("))


class TestRetries(unittest.TestCase):
    def setUp(self):
        self.delays = []

    def test_retries_transient_then_succeeds(self):
        inner = Scripted([TransientPaymentError("t"), TransientPaymentError("t"),
                          None])
        p = with_retries(inner, attempts=3, sleep=self.delays.append)
        receipt = p.charge("I1", 100)
        self.assertEqual(receipt.attempts, 3)
        self.assertEqual(self.delays, [0.5, 1.0])
        self.assertEqual(p.retries, 2)
        self.assertEqual(p.method, "fake")

    def test_gives_up_after_attempts_with_note(self):
        inner = Scripted([TransientPaymentError("t")] * 4)
        p = with_retries(inner, attempts=4, sleep=self.delays.append)
        with self.assertRaises(TransientPaymentError) as caught:
            p.charge("I1", 100)
        self.assertEqual(self.delays, [0.5, 1.0, 2.0])
        self.assertIn("gave up after 4 attempts", caught.exception.__notes__)
        self.assertEqual(inner.calls, 4)

    def test_permanent_errors_are_not_retried(self):
        inner = Scripted([PermanentPaymentError("no")])
        p = with_retries(inner, attempts=5, sleep=self.delays.append)
        with self.assertRaises(PermanentPaymentError):
            p.charge("I1", 100)
        self.assertEqual(self.delays, [])
        self.assertEqual(inner.calls, 1)

    def test_delay_is_capped(self):
        p = RetryingProcessor(Scripted([]), base_delay=1.0, max_delay=8.0)
        self.assertEqual([p.delay(k) for k in range(1, 7)],
                         [1.0, 2.0, 4.0, 8.0, 8.0, 8.0])

    def test_attempts_checked_when_used(self):
        p = with_retries(Scripted([None]), attempts=3, sleep=self.delays.append)
        p.set_params(attempts=0)
        with self.assertRaises(ValueError):
            p.charge("I1", 100)

    def test_retrying_processor_is_a_processor(self):
        self.assertIsInstance(with_retries(Scripted([])), PaymentProcessor)


class TestBilling(unittest.TestCase):
    def test_run_billing_with_fakes(self):
        fake = Scripted([None, PermanentPaymentError("I2: declined"),
                         TransientPaymentError("I3: timed out"),
                         TransientPaymentError("I3: timed out"), None])
        delays = []
        processors = {"fake": with_retries(fake, attempts=2, sleep=delays.append)}
        notifier = EmailNotifier()
        charges = [charge("I1", 1000), charge("I2", 2000, customer_id="C2"),
                   charge("I3", 3000), charge("I4", 4000),
                   charge("I5", 500, method="crypto")]
        s = run_billing(charges, processors, notifier)
        self.assertEqual((s.charged, s.declined, s.gave_up, s.unsupported),
                         (2, 1, 1, 1))
        self.assertEqual(s.charged_cents, 5000)
        self.assertEqual(s.retries, 1)
        self.assertEqual(delays, [0.5])
        self.assertEqual(s.by_method, {"fake": 2})
        self.assertEqual([cid for cid, _ in notifier.outbox], ["C2", "C00001"])
        self.assertIn("$20.00", notifier.outbox[0][1])
        self.assertEqual(s.failures[-1], ("I5", "no processor for 'crypto'"))

    def test_december_run_is_reproducible(self):
        from tinykit.data import make_company
        company = make_company()
        charges = charges_for_month(company, 2025, 12)
        self.assertEqual(len(charges), 1013)

        def run():
            delays = []
            processors = build_processors(REGISTRY, random.Random(10),
                                          sleep=delays.append)
            return run_billing(charges, processors, EmailNotifier()), delays
        (first, d1), (second, d2) = run(), run()
        self.assertEqual(first, second)
        self.assertEqual(d1, d2)
        self.assertEqual(first.charged + first.declined + first.gave_up
                         + first.unsupported, 1013)
        self.assertEqual(first.retries, len(d1))


if __name__ == "__main__":
    unittest.main()
