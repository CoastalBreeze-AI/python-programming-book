"""Linked structures, a search tree, a heap, and the support desk (Chapter 13)."""
import datetime as dt
from collections import deque
from collections.abc import Iterable, Iterator
from typing import Any

from tinykit.data import make_company


class _Node:
    """One cell of a singly linked list: a value and a reference to the next."""

    __slots__ = ("value", "next")

    def __init__(self, value: Any, next: "_Node | None" = None) -> None:
        self.value = value
        self.next = next


class LinkedList:
    """A singly linked list with head and tail references.

    push_front, pop_front, and append take constant time. Indexing isn't
    offered on purpose: reaching item i takes i steps.
    """

    def __init__(self, items: Iterable[Any] = ()) -> None:
        self._head: _Node | None = None
        self._tail: _Node | None = None
        self._size = 0
        for item in items:
            self.append(item)

    def push_front(self, value: Any) -> None:
        """Insert value before the first item."""
        self._head = _Node(value, self._head)
        if self._tail is None:
            self._tail = self._head
        self._size += 1

    def append(self, value: Any) -> None:
        """Insert value after the last item."""
        node = _Node(value)
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def pop_front(self) -> Any:
        """Remove and return the first item; raise IndexError if empty."""
        if self._head is None:
            raise IndexError("pop from empty LinkedList")
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return node.value

    def peek_front(self) -> Any:
        """Return the first item without removing it."""
        if self._head is None:
            raise IndexError("peek at empty LinkedList")
        return self._head.value

    def remove(self, value: Any) -> None:
        """Remove the first item equal to value; raise ValueError if absent."""
        previous, node = None, self._head
        while node is not None and node.value != value:
            previous, node = node, node.next
        if node is None:
            raise ValueError(f"{value!r} not in LinkedList")
        if previous is None:
            self._head = node.next
        else:
            previous.next = node.next
        if node is self._tail:
            self._tail = previous
        self._size -= 1

    def __iter__(self) -> Iterator[Any]:
        node = self._head
        while node is not None:
            yield node.value
            node = node.next

    def __len__(self) -> int:
        return self._size

    def __repr__(self) -> str:
        return f"LinkedList({list(self)!r})"


class Stack:
    """A last-in, first-out stack backed by a Python list."""

    def __init__(self) -> None:
        self._items: list[Any] = []

    def push(self, item: Any) -> None:
        """Put item on top."""
        self._items.append(item)

    def pop(self) -> Any:
        """Remove and return the top item; raise IndexError if empty."""
        if not self._items:
            raise IndexError("pop from empty Stack")
        return self._items.pop()

    def peek(self) -> Any:
        """Return the top item without removing it."""
        if not self._items:
            raise IndexError("peek at empty Stack")
        return self._items[-1]

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"Stack({self._items!r})"


class Queue:
    """A first-in, first-out queue backed by collections.deque."""

    def __init__(self) -> None:
        self._items: deque[Any] = deque()

    def enqueue(self, item: Any) -> None:
        """Add item at the back."""
        self._items.append(item)

    def dequeue(self) -> Any:
        """Remove and return the front item; raise IndexError if empty."""
        if not self._items:
            raise IndexError("dequeue from empty Queue")
        return self._items.popleft()

    def peek(self) -> Any:
        """Return the front item without removing it."""
        if not self._items:
            raise IndexError("peek at empty Queue")
        return self._items[0]

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"Queue({list(self._items)!r})"


class _TreeNode:
    """A node of a binary search tree."""

    __slots__ = ("key", "value", "left", "right")

    def __init__(self, key: Any, value: Any) -> None:
        self.key = key
        self.value = value
        self.left: _TreeNode | None = None
        self.right: _TreeNode | None = None


class TreeMap:
    """A mapping kept in key order by an unbalanced binary search tree.

    Keys must be mutually comparable with <. Search, insertion, and deletion
    take time proportional to the tree's height, which is about log2(n) for
    keys inserted in random order and n for keys inserted in sorted order.
    The methods use loops, not recursion, so a tall tree can't overflow the
    call stack.
    """

    def __init__(self, items: Iterable[tuple[Any, Any]] = ()) -> None:
        self._root: _TreeNode | None = None
        self._size = 0
        for key, value in items:
            self[key] = value

    def _find(self, key: Any) -> _TreeNode | None:
        node = self._root
        while node is not None and node.key != key:
            node = node.left if key < node.key else node.right
        return node

    def __getitem__(self, key: Any) -> Any:
        node = self._find(key)
        if node is None:
            raise KeyError(key)
        return node.value

    def get(self, key: Any, default: Any = None) -> Any:
        """Return the value for key, or default if key is absent."""
        node = self._find(key)
        return default if node is None else node.value

    def __contains__(self, key: Any) -> bool:
        return self._find(key) is not None

    def __setitem__(self, key: Any, value: Any) -> None:
        parent, node = None, self._root
        while node is not None:
            if key == node.key:
                node.value = value
                return
            parent = node
            node = node.left if key < node.key else node.right
        new = _TreeNode(key, value)
        if parent is None:
            self._root = new
        elif key < parent.key:
            parent.left = new
        else:
            parent.right = new
        self._size += 1

    def __delitem__(self, key: Any) -> None:
        parent, node = None, self._root
        while node is not None and node.key != key:
            parent = node
            node = node.left if key < node.key else node.right
        if node is None:
            raise KeyError(key)
        if node.left is not None and node.right is not None:
            # Two children: copy in the successor, the smallest
            # key on the
            # right, then delete the successor node, which has
            # no left child.
            parent, successor = node, node.right
            while successor.left is not None:
                parent, successor = successor, successor.left
            node.key, node.value = successor.key, successor.value
            node = successor
        child = node.left if node.left is not None else node.right
        if parent is None:
            self._root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child
        self._size -= 1

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[Any]:
        for key, _ in self.items():
            yield key

    def items(self) -> Iterator[tuple[Any, Any]]:
        """Yield (key, value) pairs in increasing key order."""
        stack: list[_TreeNode] = []
        node = self._root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.key, node.value
            node = node.right

    def min(self) -> Any:
        """Return the smallest key; raise KeyError if empty."""
        if self._root is None:
            raise KeyError("min of empty TreeMap")
        node = self._root
        while node.left is not None:
            node = node.left
        return node.key

    def max(self) -> Any:
        """Return the largest key; raise KeyError if empty."""
        if self._root is None:
            raise KeyError("max of empty TreeMap")
        node = self._root
        while node.right is not None:
            node = node.right
        return node.key

    def floor(self, key: Any) -> Any:
        """Return the largest key <= key, or None if there is none."""
        best, node = None, self._root
        while node is not None:
            if node.key == key:
                return node.key
            if key < node.key:
                node = node.left
            else:
                best, node = node.key, node.right
        return best

    def ceiling(self, key: Any) -> Any:
        """Return the smallest key >= key, or None if there is none."""
        best, node = None, self._root
        while node is not None:
            if node.key == key:
                return node.key
            if key < node.key:
                best, node = node.key, node.left
            else:
                node = node.right
        return best

    def range(self, lo: Any, hi: Any) -> list[tuple[Any, Any]]:
        """Return the (key, value) pairs with lo <= key < hi, in key order."""
        result: list[tuple[Any, Any]] = []
        stack: list[_TreeNode] = []
        node = self._root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                # Keys left of a node below lo are all too
                # small: skip them.
                node = node.left if lo < node.key else None
            node = stack.pop()
            if node.key >= hi:
                break
            if node.key >= lo:
                result.append((node.key, node.value))
            node = node.right
        return result

    def height(self) -> int:
        """Return the number of nodes on the longest root-to-leaf path."""
        if self._root is None:
            return 0
        levels, frontier = 0, deque([self._root])
        while frontier:
            levels += 1
            for _ in range(len(frontier)):
                node = frontier.popleft()
                for child in (node.left, node.right):
                    if child is not None:
                        frontier.append(child)
        return levels

    def __repr__(self) -> str:
        return f"TreeMap({list(self.items())!r})"


class MinHeap:
    """A binary min-heap stored in a list, compatible with heapq's layout.

    The children of index i are at 2*i + 1 and 2*i + 2. Every item is <= its
    children, so the smallest item is at index 0.
    """

    def __init__(self, items: Iterable[Any] = ()) -> None:
        self._items = list(items)
        # Bottom-up construction: sift down every internal node,
        # last first.
        for i in reversed(range(len(self._items) // 2)):
            self._sift_down(i)

    def _sift_up(self, i: int) -> None:
        items = self._items
        while i > 0:
            parent = (i - 1) // 2
            if not items[i] < items[parent]:
                break
            items[i], items[parent] = items[parent], items[i]
            i = parent

    def _sift_down(self, i: int) -> None:
        items, n = self._items, len(self._items)
        while True:
            smallest, left, right = i, 2 * i + 1, 2 * i + 2
            if left < n and items[left] < items[smallest]:
                smallest = left
            if right < n and items[right] < items[smallest]:
                smallest = right
            if smallest == i:
                return
            items[i], items[smallest] = items[smallest], items[i]
            i = smallest

    def push(self, item: Any) -> None:
        """Add item in O(log n) time."""
        self._items.append(item)
        self._sift_up(len(self._items) - 1)

    def pop(self) -> Any:
        """Remove and return the smallest item; raise IndexError if empty."""
        if not self._items:
            raise IndexError("pop from empty MinHeap")
        last = self._items.pop()
        if not self._items:
            return last
        smallest, self._items[0] = self._items[0], last
        self._sift_down(0)
        return smallest

    def peek(self) -> Any:
        """Return the smallest item without removing it."""
        if not self._items:
            raise IndexError("peek at empty MinHeap")
        return self._items[0]

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"MinHeap({self._items!r})"


def heapsort(items: Iterable[Any]) -> list[Any]:
    """Return a new sorted list, using MinHeap (O(n log n), not stable)."""
    heap = MinHeap(items)
    return [heap.pop() for _ in range(len(heap))]


def month_tickets(company: dict, year: int, month: int) -> list[dict]:
    """Return the company's tickets opened in the given month, in time order."""
    return [t for t in company["tickets"]
            if t["opened"].year == year and t["opened"].month == month]


# At equal times, free the agent before the arrival.
_FINISH, _ARRIVAL = 0, 1


def simulate_desk(tickets: list[dict], agents: int,
                  policy: str = "priority") -> list[dict]:
    """Run the support desk and return one record per ticket.

    Each of `agents` agents works on one ticket at a time, around the clock,
    for the ticket's hours_to_resolve. Waiting tickets are served by
    `policy`: "priority" (highest priority first, then earliest opened) or
    "fcfs" (first come, first served). Each record has ticket_id, priority,
    opened, started, finished, and wait_hours.
    """
    if agents < 1:
        raise ValueError(f"agents must be at least 1, got {agents}")
    if policy not in ("priority", "fcfs"):
        raise ValueError(f"unknown policy {policy!r}")
    events = MinHeap((t["opened"], _ARRIVAL, i, t) for i, t in enumerate(tickets))
    # Event tie-breaker, so tickets are never compared.
    seq = len(tickets)
    waiting_heap, waiting_fifo = MinHeap(), Queue()
    free, records = agents, []

    def start(ticket: dict, now: dt.datetime) -> None:
        nonlocal free, seq
        free -= 1
        finish = now + dt.timedelta(hours=ticket["hours_to_resolve"])
        records.append({"ticket_id": ticket["ticket_id"],
                        "priority": ticket["priority"],
                        "opened": ticket["opened"], "started": now,
                        "finished": finish,
                        "wait_hours": (now - ticket["opened"]).total_seconds()
                        / 3600})
        events.push((finish, _FINISH, seq, ticket))
        seq += 1

    while events:
        now, kind, order, ticket = events.pop()
        if kind == _ARRIVAL:
            if free > 0:
                start(ticket, now)
            elif policy == "priority":
                waiting_heap.push((-ticket["priority"], ticket["opened"], order,
                                   ticket))
            else:
                waiting_fifo.enqueue(ticket)
        else:
            free += 1
            if waiting_heap:
                start(waiting_heap.pop()[-1], now)
            elif waiting_fifo:
                start(waiting_fifo.dequeue(), now)
    return records


def percentile(values: list[float], p: float) -> float:
    """Return the nearest-rank p-th percentile (0 < p <= 100) of values."""
    if not values or not 0 < p <= 100:
        raise ValueError("need values and 0 < p <= 100")
    ordered = sorted(values)
    # ceil(p * n / 100) without floats
    rank = -(-p * len(ordered) // 100)
    return ordered[int(rank) - 1]


def wait_report(records: list[dict]) -> dict[int, tuple[int, float, float]]:
    """Return {priority: (count, mean wait, 90th percentile wait)} in hours."""
    by_priority: dict[int, list[float]] = {}
    for record in records:
        by_priority.setdefault(record["priority"], []).append(record["wait_hours"])
    return {p: (len(w), sum(w) / len(w), percentile(w, 90))
            for p, w in sorted(by_priority.items(), reverse=True)}


def offered_load(tickets: list[dict], hours: float) -> float:
    """Return the work in tickets divided by the hours available to do it."""
    return sum(t["hours_to_resolve"] for t in tickets) / hours

