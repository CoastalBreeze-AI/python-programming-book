"""Tests for tinykit/index.py (Chapter 6).

None of these tests depends on the hash values of strings, which change
from run to run unless PYTHONHASHSEED is set.
"""
import unittest
from collections import Counter

from tinykit import index
from tinykit.data import make_company


class TestHashTable(unittest.TestCase):

    def test_put_get_replace(self):
        table = index.new_table()
        index.put(table, "a", 1)
        index.put(table, "b", 2)
        index.put(table, "a", 3)
        self.assertEqual(index.get(table, "a"), 3)
        self.assertEqual(index.get(table, "b"), 2)
        self.assertEqual(table["size"], 2)
        self.assertIsNone(index.get(table, "zzz"))
        self.assertEqual(index.get(table, "zzz", 0), 0)

    def test_contains_and_none_values(self):
        table = index.new_table()
        index.put(table, "x", None)
        self.assertTrue(index.contains(table, "x"))
        self.assertFalse(index.contains(table, "y"))

    def test_delete(self):
        table = index.new_table()
        for k in range(20):
            index.put(table, k, k * k)
        index.delete(table, 7)
        self.assertFalse(index.contains(table, 7))
        self.assertEqual(table["size"], 19)
        self.assertEqual(index.get(table, 8), 64)
        with self.assertRaises(KeyError):
            index.delete(table, 7)

    def test_resize_keeps_load_at_most_max(self):
        table = index.new_table(capacity=2)
        for k in range(1000):
            index.put(table, k, str(k))
            self.assertLessEqual(table["size"] / len(table["buckets"]),
                                 index.MAX_LOAD)
        self.assertEqual(len(table["buckets"]), 2048)
        for k in range(1000):
            self.assertEqual(index.get(table, k), str(k))

    def test_items_and_stats(self):
        table = index.new_table()
        for k in range(6):
            index.put(table, k, -k)
        self.assertEqual(sorted(index.items(table)),
                         [(k, -k) for k in range(6)])
        stats = index.table_stats(table)
        self.assertEqual(stats["size"], 6)
        self.assertEqual(stats["capacity"], 8)
        self.assertEqual(stats["longest"], 1)  # hash(k) == k for small ints
        self.assertEqual(stats["empty"], 2)
        self.assertEqual(stats["chains"], {0: 2, 1: 6})

    def test_bad_hash_still_correct(self):
        table = index.new_table(hash_fn=lambda key: 0)
        for k in range(50):
            index.put(table, f"k{k}", k)
        self.assertEqual(index.get(table, "k31"), 31)
        self.assertEqual(index.table_stats(table)["longest"], 50)

    def test_bad_capacity(self):
        with self.assertRaises(ValueError):
            index.new_table(0)

    def test_agrees_with_dict(self):
        table, reference = index.new_table(), {}
        for k in range(300):
            key = (k % 17, f"s{k % 23}")
            index.put(table, key, k)
            reference[key] = k
        for key in list(reference)[::3]:
            index.delete(table, key)
            del reference[key]
        self.assertEqual(sorted(index.items(table)), sorted(reference.items()))


RECORDS = [
    {"id": 1, "region": "north", "plan": "basic"},
    {"id": 2, "region": "south", "plan": "basic"},
    {"id": 3, "region": "north", "plan": "premium"},
    {"id": 4, "region": None, "plan": "basic"},
]


class TestPatterns(unittest.TestCase):

    def test_index_by(self):
        by_id = index.index_by(RECORDS, "id")
        self.assertIs(by_id[3], RECORDS[2])
        with self.assertRaises(ValueError):
            index.index_by(RECORDS, "region")

    def test_group_by_order_and_none(self):
        groups = index.group_by(RECORDS, "region")
        self.assertEqual(list(groups), ["north", "south", None])
        self.assertEqual([r["id"] for r in groups["north"]], [1, 3])

    def test_tuple_and_callable_keys(self):
        groups = index.group_by(RECORDS, ("region", "plan"))
        self.assertIn(("north", "premium"), groups)
        counts = index.count_by(RECORDS, lambda r: r["id"] % 2)
        self.assertEqual(counts, Counter({1: 2, 0: 2}))

    def test_count_by(self):
        self.assertEqual(index.count_by(RECORDS, "plan").most_common(1),
                         [("basic", 3)])

    def test_inner_and_left_join(self):
        left = [{"k": 1, "a": "x"}, {"k": 2, "a": "y"}, {"k": None, "a": "z"}]
        right = [{"k": 1, "b": 10}, {"k": 1, "b": 11}, {"k": None, "b": 99}]
        inner = index.join(left, right, "k")
        self.assertEqual(inner, [{"k": 1, "a": "x", "b": 10},
                                 {"k": 1, "a": "x", "b": 11}])
        outer = index.join(left, right, "k", how="left")
        self.assertEqual(len(outer), 4)
        self.assertEqual(outer[2], {"k": 2, "a": "y", "b": None})
        self.assertEqual(outer[3], {"k": None, "a": "z", "b": None})

    def test_join_suffix_and_composite_key(self):
        left = [{"p": "a", "q": 1, "v": 5}]
        right = [{"p": "a", "q": 1, "v": 6}, {"p": "a", "q": 2, "v": 7}]
        self.assertEqual(index.join(left, right, ("p", "q")),
                         [{"p": "a", "q": 1, "v": 5, "v_right": 6}])
        with self.assertRaises(ValueError):
            index.join(left, right, "p", how="outer")

    def test_normalize_email(self):
        self.assertEqual(index.normalize_email(" Ana.Chen+news@Example.COM "),
                         "ana.chen@example.com")

    def test_find_duplicates(self):
        groups = index.find_duplicates(RECORDS, "plan")
        self.assertEqual([[r["id"] for r in g] for g in groups], [[1, 2, 4]])


class TestCompany(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.company = make_company()

    def test_join_customers_subscriptions(self):
        joined = index.join(self.company["customers"],
                            self.company["subscriptions"], "customer_id")
        self.assertEqual(len(joined), 2000)
        churned = sum(r["end_date"] is not None for r in joined)
        self.assertEqual(churned, 942)

    def test_counts_match_data_facts(self):
        counts = index.count_by(self.company["tickets"], "category")
        self.assertEqual(counts["technical"], 3266)
        self.assertEqual(counts["cancellation"], 657)

    def test_emails_unique(self):
        emails = index.find_duplicates(
            self.company["customers"],
            lambda c: index.normalize_email(c["email"]))
        self.assertEqual(emails, [])


if __name__ == "__main__":
    unittest.main()
