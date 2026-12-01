"""Tests for tinykit.structures (Chapter 13)."""
import heapq
import random
import unittest

from tinykit.data import make_company
from tinykit.structures import (LinkedList, MinHeap, Queue, Stack, TreeMap,
                                heapsort, month_tickets, percentile,
                                simulate_desk, wait_report)


class TestLinkedList(unittest.TestCase):
    def test_front_and_back(self):
        items = LinkedList([2, 3])
        items.push_front(1)
        items.append(4)
        self.assertEqual(list(items), [1, 2, 3, 4])
        self.assertEqual(len(items), 4)
        self.assertEqual(items.pop_front(), 1)
        self.assertEqual(items.peek_front(), 2)

    def test_empty_and_tail(self):
        items = LinkedList()
        with self.assertRaises(IndexError):
            items.pop_front()
        items.append("a")
        self.assertEqual(items.pop_front(), "a")
        items.append("b")  # The tail must have been reset when the list emptied.
        self.assertEqual(list(items), ["b"])

    def test_remove(self):
        items = LinkedList([1, 2, 3, 2])
        items.remove(2)
        self.assertEqual(list(items), [1, 3, 2])
        items.remove(2)
        items.append(9)  # Removing the tail must move the tail reference.
        self.assertEqual(list(items), [1, 3, 9])
        with self.assertRaises(ValueError):
            items.remove(7)


class TestStackQueue(unittest.TestCase):
    def test_stack_is_lifo(self):
        stack = Stack()
        for x in "abc":
            stack.push(x)
        self.assertEqual(stack.peek(), "c")
        self.assertEqual([stack.pop() for _ in range(3)], ["c", "b", "a"])
        with self.assertRaises(IndexError):
            stack.pop()

    def test_queue_is_fifo(self):
        queue = Queue()
        for x in "abc":
            queue.enqueue(x)
        self.assertEqual(queue.peek(), "a")
        self.assertEqual([queue.dequeue() for _ in range(3)], ["a", "b", "c"])
        self.assertEqual(len(queue), 0)
        with self.assertRaises(IndexError):
            queue.dequeue()


class TestTreeMap(unittest.TestCase):
    def setUp(self):
        rng = random.Random(13)
        self.reference = {}
        self.tree = TreeMap()
        for _ in range(500):
            key = rng.randrange(1000)
            self.reference[key] = key * 10
            self.tree[key] = key * 10
        for key in rng.sample(sorted(self.reference), 150):
            del self.reference[key]
            del self.tree[key]

    def test_matches_sorted_dict(self):
        self.assertEqual(len(self.tree), len(self.reference))
        self.assertEqual(list(self.tree.items()), sorted(self.reference.items()))
        for key in range(1000):
            self.assertEqual(key in self.tree, key in self.reference)
            self.assertEqual(self.tree.get(key), self.reference.get(key))

    def test_floor_ceiling_range(self):
        keys = sorted(self.reference)
        for probe in range(-5, 1006, 7):
            below = [k for k in keys if k <= probe]
            above = [k for k in keys if k >= probe]
            self.assertEqual(self.tree.floor(probe), below[-1] if below else None)
            self.assertEqual(self.tree.ceiling(probe), above[0] if above else None)
        expected = [(k, self.reference[k]) for k in keys if 200 <= k < 450]
        self.assertEqual(self.tree.range(200, 450), expected)
        self.assertEqual(self.tree.min(), keys[0])
        self.assertEqual(self.tree.max(), keys[-1])

    def test_missing_key_and_sorted_height(self):
        with self.assertRaises(KeyError):
            self.tree[5000]
        with self.assertRaises(KeyError):
            del self.tree[5000]
        tall = TreeMap((k, None) for k in range(3000))
        self.assertEqual(tall.height(), 3000)  # No RecursionError.
        self.assertEqual(TreeMap().height(), 0)


class TestMinHeap(unittest.TestCase):
    def test_against_heapq(self):
        rng = random.Random(1964)
        mine, theirs = MinHeap(), []
        for _ in range(2000):
            if theirs and rng.random() < 0.4:
                self.assertEqual(mine.pop(), heapq.heappop(theirs))
            else:
                x = rng.randrange(100)
                mine.push(x)
                heapq.heappush(theirs, x)
            self.assertEqual(len(mine), len(theirs))
            if theirs:
                self.assertEqual(mine.peek(), theirs[0])

    def test_build_and_heapsort(self):
        rng = random.Random(7)
        data = [rng.random() for _ in range(1000)]
        heap = MinHeap(data)
        reference = list(data)
        heapq.heapify(reference)
        self.assertEqual(heap._items, reference)  # Same layout as heapq.
        self.assertEqual(heapsort(data), sorted(data))
        with self.assertRaises(IndexError):
            MinHeap().pop()


class TestDesk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tickets = month_tickets(make_company(), 2022, 12)

    def test_every_ticket_served_once(self):
        for policy in ("priority", "fcfs"):
            records = simulate_desk(self.tickets, 3, policy)
            self.assertEqual(sorted(r["ticket_id"] for r in records),
                             sorted(t["ticket_id"] for t in self.tickets))
            self.assertTrue(all(r["wait_hours"] >= 0 for r in records))

    def test_agents_never_overbooked(self):
        records = simulate_desk(self.tickets, 2)
        changes = sorted([(r["started"], 1) for r in records]
                         + [(r["finished"], -1) for r in records],
                         key=lambda e: (e[0], e[1]))
        busy = 0
        for _, change in changes:
            busy += change
            self.assertLessEqual(busy, 2)

    def test_priority_helps_urgent_tickets(self):
        fcfs = wait_report(simulate_desk(self.tickets, 2, "fcfs"))
        prio = wait_report(simulate_desk(self.tickets, 2, "priority"))
        self.assertLess(prio[4][1], fcfs[4][1])

    def test_percentile_and_errors(self):
        self.assertEqual(percentile([5, 1, 4, 2, 3], 90), 5)
        self.assertEqual(percentile(list(range(1, 11)), 90), 9)
        with self.assertRaises(ValueError):
            simulate_desk(self.tickets, 0)
        with self.assertRaises(ValueError):
            simulate_desk(self.tickets, 2, "random")


if __name__ == "__main__":
    unittest.main()
