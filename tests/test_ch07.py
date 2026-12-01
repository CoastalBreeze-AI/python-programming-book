"""Tests for tinykit.text (Chapter 7)."""
import unittest
from collections import Counter

from tinykit.data import make_catalog, make_company
from tinykit.text import (TICKET_RULES, classify, extract_codes, jaccard,
                          name_key, normalize, slugify, strip_accents, tokenize)


class TestNormalize(unittest.TestCase):
    def test_case_space_and_punctuation(self):
        self.assertEqual(normalize("  WHY did   my\tbill go up??  "),
                         "why did my bill go up")

    def test_compatibility_characters(self):
        self.assertEqual(normalize("ＴＶ ﬁx"), "tv fix")

    def test_canonical_equivalence(self):
        self.assertEqual(normalize("Pe\u00f1a"), normalize("Pen\u0303a"))

    def test_case_folding(self):
        self.assertEqual(normalize("STRASSE"), normalize("straße"))

    def test_empty(self):
        self.assertEqual(normalize("  ?! "), "")


class TestTokenize(unittest.TestCase):
    def test_apostrophes_kept(self):
        self.assertEqual(tokenize("Can't log in on TV!! pls help"),
                         ["can't", "log", "in", "on", "tv", "pls", "help"])

    def test_accented_words(self):
        self.assertEqual(tokenize("Zoë Peña"), ["zoë", "peña"])

    def test_underscore_splits(self):
        self.assertEqual(tokenize("mailed_check"), ["mailed", "check"])


class TestExtractCodes(unittest.TestCase):
    def test_any_case_in_order(self):
        self.assertEqual(extract_codes("e512 then E404"), ["E512", "E404"])

    def test_word_boundaries(self):
        self.assertEqual(extract_codes("E1012 XE330 E33 (E101)"), ["E101"])

    def test_company_counts(self):
        tickets = make_company()["tickets"]
        counts = Counter(c for t in tickets for c in extract_codes(t["text"]))
        self.assertEqual(counts, Counter({"E512": 142, "E204": 136, "E404": 131,
                                          "E101": 129, "E330": 123}))


class TestClassify(unittest.TestCase):
    def test_first_rule_wins(self):
        rules = [("a", {"cancel"}), ("b", {"bill"})]
        self.assertEqual(classify("cancel my bill", rules), "a")
        self.assertEqual(classify("my BILL", rules), "b")

    def test_default(self):
        self.assertEqual(classify("hello", TICKET_RULES), "unknown")
        self.assertEqual(classify("hello", TICKET_RULES, default="?"), "?")

    def test_ticket_rules_on_company(self):
        tickets = make_company()["tickets"]
        correct = sum(classify(t["text"], TICKET_RULES) == t["category"]
                      for t in tickets)
        self.assertEqual(correct, 7887)


class TestJaccard(unittest.TestCase):
    def test_values(self):
        self.assertAlmostEqual(jaccard("no sound on tv", "No sound on mobile!"), 0.6)
        self.assertEqual(jaccard("a b", "c d"), 0.0)
        self.assertEqual(jaccard("", "  "), 1.0)

    def test_symmetric(self):
        a, b = "reset my password", "change my email address"
        self.assertEqual(jaccard(a, b), jaccard(b, a))


class TestFolding(unittest.TestCase):
    def test_strip_accents(self):
        self.assertEqual(strip_accents("Østergaard Peña Müller"),
                         "Ostergaard Pena Muller")
        self.assertEqual(strip_accents("Æsir"), "AEsir")

    def test_slugify(self):
        self.assertEqual(slugify("The Paper Café"), "the-paper-cafe")
        self.assertEqual(slugify("  Señor O'Brien & Sons!"), "senor-obrien-sons")

    def test_slugify_empty_raises(self):
        with self.assertRaises(ValueError):
            slugify("¿¡!?")

    def test_catalog_slugs_ascii_and_unique(self):
        slugs = [slugify(m["title"]) for m in make_catalog()]
        self.assertTrue(all(s.isascii() for s in slugs))
        self.assertEqual(len(set(slugs)), len(slugs))

    def test_name_key(self):
        self.assertEqual(name_key("  PEN\u0303A, José "), "pena jose")
        self.assertEqual(name_key("Liam O\u2019Brien"), name_key("liam o'brien"))

    def test_name_key_matches_emails(self):
        for c in make_company()["customers"]:
            local = c["email"].split("@")[0].rstrip("0123456789")
            self.assertEqual(local, name_key(c["name"]).replace(" ", "."))


if __name__ == "__main__":
    unittest.main()
