"""Chapter 13 demonstrations: Listings 13.4, 13.6, 13.8, 13.9, 13.12, 13.13,
13.17, 13.22.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch13_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 13.4 ----
class DNode:
    """A node with references in both directions."""

    __slots__ = ("value", "prev", "next")

    def __init__(self, value=None):
        self.value = value
        # A lone node is a circle of one.
        self.prev = self.next = self


class DList:
    """A circular doubly linked list with a single sentinel node."""

    def __init__(self):
        self.sentinel = DNode()

    def insert_after(self, node: DNode, value) -> DNode:
        new = DNode(value)
        new.prev, new.next = node, node.next
        node.next.prev = new
        node.next = new
        return new

    def push_front(self, value) -> DNode:
        return self.insert_after(self.sentinel, value)

    def unlink(self, node: DNode) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def move_to_front(self, node: DNode) -> None:
        self.unlink(node)
        node.prev, node.next = self.sentinel, self.sentinel.next
        self.sentinel.next.prev = node
        self.sentinel.next = node

    def __iter__(self):
        node = self.sentinel.next
        while node is not self.sentinel:
            yield node.value
            node = node.next


# Recently viewed titles: a dict finds a node in O(1), the list
# keeps the order.
recent, where = DList(), {}
for title in ["M0007", "M0042", "M0100", "M0042", "M0007", "M0256"]:
    if title in where:
        recent.move_to_front(where[title])
    else:
        where[title] = recent.push_front(title)
print("after six views:", list(recent))
# The node before the sentinel is the last one.
oldest = recent.sentinel.prev
recent.unlink(oldest)
del where[oldest.value]
print(f"most recent first: {list(recent)}, evicted {oldest.value}")


# ---- Listing 13.6 ----
from tinykit.structures import Stack

OPENERS = {")": "(", "]": "[", "}": "{"}


def first_mismatch(text: str) -> int | None:
    """Return the index of the first unmatched bracket, or None if balanced."""
    stack = Stack()
    for i, char in enumerate(text):
        if char in "([{":
            stack.push((char, i))
        elif char in OPENERS:
            if not stack or stack.peek()[0] != OPENERS[char]:
                return i
            stack.pop()
    return stack.pop()[1] if stack else None


for text in ['{"plan": [1, (2, 3)]}', "total = (a + b] * c", "f(g(x)",
             "print('done')", "]["]:
    print(f"{text!r:26} -> {first_mismatch(text)}")


# ---- Listing 13.8 ----
from collections import deque
from dataclasses import dataclass


@dataclass
class Tree:
    value: str
    left: "Tree | None" = None
    right: "Tree | None" = None


def preorder(t: Tree | None) -> list[str]:
    return [] if t is None else [t.value] + preorder(t.left) + preorder(t.right)


def inorder(t: Tree | None) -> list[str]:
    return [] if t is None else inorder(t.left) + [t.value] + inorder(t.right)


def postorder(t: Tree | None) -> list[str]:
    return [] if t is None else postorder(t.left) + postorder(t.right) + [t.value]


def level_order(t: Tree | None) -> list[str]:
    result, queue = [], deque([t] if t else [])
    while queue:
        node = queue.popleft()
        result.append(node.value)
        for child in (node.left, node.right):
            if child is not None:
                queue.append(child)
    return result


root = Tree("F", Tree("B", Tree("A"), Tree("D", Tree("C"), Tree("E"))),
            Tree("G", None, Tree("I", Tree("H"))))
for visit in (preorder, inorder, postorder, level_order):
    print(f"{visit.__name__:<12} {' '.join(visit(root))}")


# ---- Listing 13.9 ----
import ast
import operator

OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub,
             ast.Mult: operator.mul, ast.Div: operator.truediv}
SYMBOLS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}


def evaluate(node: ast.expr) -> float:
    """Evaluate an arithmetic expression tree by a postorder traversal."""
    match node:
        case ast.Constant(value=int() | float() as value):
            return value
        case ast.BinOp(left, op, right) if type(op) in OPERATORS:
            return OPERATORS[type(op)](evaluate(left), evaluate(right))
        case _:
            raise ValueError(f"unsupported syntax: {ast.dump(node)}")


def postfix(node: ast.expr) -> str:
    """Write the tree in postfix order: operands first, then the operator."""
    if isinstance(node, ast.BinOp):
        symbol = SYMBOLS[type(node.op)]
        return f"{postfix(node.left)} {postfix(node.right)} {symbol}"
    return str(node.value)


tree = ast.parse("(3 + 4) * (10 - 2) / 4", mode="eval").body
print(ast.dump(tree.left.left))
print("postfix:", postfix(tree))
print("value:  ", evaluate(tree))
try:
    evaluate(ast.parse("__import__('os')", mode="eval").body)
except ValueError as error:
    print("refused:", str(error)[:50], "...")


# ---- Listing 13.12 ----
import math
import random
import time

from tinykit.structures import TreeMap

rng = random.Random(13)
print(f"{'n':>5} {'log2 n':>7} {'random':>7} {'sorted':>7} {'build random':>13}"
      f" {'build sorted':>13}")
for n in (500, 1000, 2000, 4000):
    keys = list(range(n))
    shuffled = rng.sample(keys, n)
    start = time.perf_counter()
    random_tree = TreeMap((k, None) for k in shuffled)
    middle = time.perf_counter()
    sorted_tree = TreeMap((k, None) for k in keys)
    end = time.perf_counter()
    print(f"{n:>5} {math.log2(n):>7.1f} {random_tree.height():>7}"
          f" {sorted_tree.height():>7} {(middle - start) * 1000:>10.1f} ms"
          f" {(end - middle) * 1000:>10.1f} ms")


# ---- Listing 13.13 ----
import bisect
import datetime as dt

from tinykit.data import make_company
from tinykit.structures import TreeMap, month_tickets

december = month_tickets(make_company(), 2022, 12)
by_time = TreeMap()
for ticket in december:  # Several tickets can share a minute.
    opened = ticket["opened"]
    by_time[opened] = by_time.get(opened, []) + [ticket["ticket_id"]]

noon = dt.datetime(2022, 12, 25, 12, 0)
print("tickets:", len(december), "distinct times:", len(by_time), "height:",
      by_time.height())
print("first:", by_time.min(), "last:", by_time.max())
print("last before noon on the 25th: ", by_time.floor(noon))
print("first after noon on the 25th: ", by_time.ceiling(noon))
christmas = by_time.range(dt.datetime(2022, 12, 25), dt.datetime(2022, 12, 26))
print("opened on the 25th:", " ".join(i for _, ids in christmas for i in ids))

# For data that doesn't change, a sorted list and bisect answer
# the same questions.
times = sorted(by_time)
before_noon = times[bisect.bisect_right(times, noon) - 1]
print("bisect agrees:", before_noon == by_time.floor(noon))


# ---- Listing 13.17 ----
import heapq
import itertools

_REMOVED = "<removed>"


class UpdatablePQ:
    """A min-priority queue whose items can change priority or be removed."""

    def __init__(self) -> None:
        self._heap: list[list] = []
        self._entries: dict[str, list] = {}
        self._counter = itertools.count()

    def push(self, item: str, priority: int) -> None:
        """Add item, or change its priority if it is already queued."""
        if item in self._entries:
            self.remove(item)
        entry = [priority, next(self._counter), item]
        self._entries[item] = entry
        heapq.heappush(self._heap, entry)

    def remove(self, item: str) -> None:
        """Mark item's entry as removed; it stays in the heap until popped."""
        entry = self._entries.pop(item)
        entry[-1] = _REMOVED

    def pop(self) -> tuple[str, int]:
        """Remove and return the (item, priority) with the smallest priority."""
        while self._heap:
            priority, _, item = heapq.heappop(self._heap)
            if item is not _REMOVED:
                del self._entries[item]
                return item, priority
        raise KeyError("pop from empty UpdatablePQ")

    def __len__(self) -> int:
        return len(self._entries)


queue = UpdatablePQ()
for ticket, priority in [("T1", -2), ("T2", -3), ("T3", -1), ("T4", -2)]:
    # Negated, so the most urgent is smallest.
    queue.push(ticket, priority)
# T3 is escalated to priority 4.
queue.push("T3", -4)
# T4's customer solved it themselves.
queue.remove("T4")
print("live:", len(queue), " entries in heap:", len(queue._heap))
print([queue.pop() for _ in range(len(queue))])


# ---- Listing 13.22 ----
import math
import random


class AVLNode:
    __slots__ = ("key", "left", "right", "height")

    def __init__(self, key):
        self.key, self.left, self.right, self.height = key, None, None, 1


def height(node: AVLNode | None) -> int:
    return node.height if node is not None else 0


def update(node: AVLNode) -> None:
    node.height = 1 + max(height(node.left), height(node.right))


def balance(node: AVLNode) -> int:
    return height(node.left) - height(node.right)


def rotate_right(y: AVLNode) -> AVLNode:
    x = y.left
    y.left, x.right = x.right, y
    update(y)
    update(x)
    return x


def rotate_left(x: AVLNode) -> AVLNode:
    y = x.right
    x.right, y.left = y.left, x
    update(x)
    update(y)
    return y


def rebalance(node: AVLNode) -> AVLNode:
    update(node)
    # Left side too tall.
    if balance(node) > 1:
        # Left-right case: straighten first.
        if balance(node.left) < 0:
            node.left = rotate_left(node.left)
        return rotate_right(node)
    # Right side too tall.
    if balance(node) < -1:
        if balance(node.right) > 0:         # Right-left case.
            node.right = rotate_right(node.right)
        return rotate_left(node)
    return node


def insert(node: AVLNode | None, key) -> AVLNode:
    """Insert key below node and return the new root of that subtree."""
    if node is None:
        return AVLNode(key)
    if key < node.key:
        node.left = insert(node.left, key)
    elif key > node.key:
        node.right = insert(node.right, key)
    return rebalance(node)


def check(node: AVLNode | None, lo=-math.inf, hi=math.inf) -> int:
    """Verify order, balance, and stored heights; return the height."""
    if node is None:
        return 0
    assert lo < node.key < hi, "order violated"
    left, right = check(node.left, lo, node.key), check(node.right, node.key, hi)
    assert abs(left - right) <= 1 and node.height == 1 + max(left, right)
    return node.height


rng = random.Random(1962)
print(f"{'n':>7} {'sorted':>7} {'random':>7} {'lg(n+1)':>8} {'AVL bound':>10}")
for n in (10, 100, 1_000, 10_000, 100_000):
    in_order = shuffled = None
    for key in range(n):
        in_order = insert(in_order, key)
    for key in rng.sample(range(n), n):
        shuffled = insert(shuffled, key)
    bound = 1.4405 * math.log2(n + 2) - 0.3277
    print(f"{n:>7} {check(in_order):>7} {check(shuffled):>7}"
          f" {math.ceil(math.log2(n + 1)):>8} {bound:>10.2f}")
