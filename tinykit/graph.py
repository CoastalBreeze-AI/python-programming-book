"""Graphs and graph algorithms for the company's networks (Chapter 14)."""

import heapq
from collections import deque
from collections.abc import Hashable, Iterable, Iterator
from dataclasses import dataclass, field

Node = Hashable


class Graph:
    """A directed or undirected graph stored as a dict of dicts.

    _succ[u] maps each successor of u to the edge's weight; _pred[v] maps
    each predecessor of v. In an undirected graph they are the same dict.
    """

    def __init__(self, directed: bool = False) -> None:
        self.directed = directed
        self._succ: dict[Node, dict[Node, float]] = {}
        self._pred = {} if directed else self._succ

    @classmethod
    def from_edges(cls, edges: Iterable[tuple], directed: bool = False) -> "Graph":
        """Build a graph from (u, v) pairs or (u, v, weight) triples."""
        graph = cls(directed)
        for edge in edges:
            graph.add_edge(*edge)
        return graph

    def add_node(self, node: Node) -> None:
        """Add node with no edges; adding an existing node does nothing."""
        if node not in self._succ:
            self._succ[node] = {}
            if self.directed:
                self._pred[node] = {}

    def add_edge(self, u: Node, v: Node, weight: float = 1) -> None:
        """Add the edge u-v (u -> v if directed), replacing any old weight."""
        self.add_node(u)
        self.add_node(v)
        self._succ[u][v] = weight
        self._pred[v][u] = weight

    def remove_edge(self, u: Node, v: Node) -> None:
        """Remove the edge u-v; raise KeyError if there is no such edge."""
        if not self.has_edge(u, v):
            raise KeyError(f"no edge {u!r}-{v!r}")
        del self._succ[u][v]
        if self.directed or u != v:
            del self._pred[v][u]

    def remove_node(self, node: Node) -> None:
        """Remove node and every edge that touches it."""
        for v in list(self._succ[node]):
            self.remove_edge(node, v)
        for u in list(self._pred[node]):
            self.remove_edge(u, node)
        del self._succ[node]
        if self.directed:
            del self._pred[node]

    def has_edge(self, u: Node, v: Node) -> bool:
        """Return True if the edge u-v (u -> v if directed) exists."""
        return u in self._succ and v in self._succ[u]

    def weight(self, u: Node, v: Node) -> float:
        """Return the weight of the edge u-v."""
        return self._succ[u][v]

    def nodes(self) -> list[Node]:
        """Return the nodes in the order they were added."""
        return list(self._succ)

    def neighbors(self, u: Node) -> list[Node]:
        """Return the nodes that u has an edge to."""
        return list(self._succ[u])

    def out_edges(self, u: Node) -> list[tuple[Node, float]]:
        """Return (v, weight) for every edge leaving u."""
        return list(self._succ[u].items())

    def predecessors(self, v: Node) -> list[Node]:
        """Return the nodes with an edge to v (the neighbors, if undirected)."""
        return list(self._pred[v])

    def degree(self, u: Node) -> int:
        """Return the number of edges leaving u (all of u's edges, if undirected)."""
        return len(self._succ[u])

    def in_degree(self, v: Node) -> int:
        """Return the number of edges entering v."""
        return len(self._pred[v])

    def edges(self) -> list[tuple[Node, Node, float]]:
        """Return every edge once, as (u, v, weight)."""
        result = []
        done = set()
        for u, targets in self._succ.items():
            for v, w in targets.items():
                if self.directed or v not in done:
                    result.append((u, v, w))
            done.add(u)
        return result

    def copy(self) -> "Graph":
        """Return an independent copy of the graph."""
        twin = Graph(self.directed)
        for node in self._succ:
            twin.add_node(node)
        for u, v, w in self.edges():
            twin.add_edge(u, v, w)
        return twin

    def __len__(self) -> int:
        return len(self._succ)

    def __contains__(self, node: object) -> bool:
        return node in self._succ

    def __iter__(self) -> Iterator[Node]:
        return iter(self._succ)

    def __repr__(self) -> str:
        return (f"Graph(directed={self.directed}, nodes={len(self)}, "
                f"edges={len(self.edges())})")


def bfs(graph: Graph, source: Node) -> tuple[dict, dict]:
    """Breadth-first search from source; return (dist, parent).

    dist[v] counts the edges on a shortest path to v, and parent[v] is the
    node before v on it (None for source). Unreachable nodes are absent.
    """
    if source not in graph:
        raise KeyError(f"unknown node {source!r}")
    dist = {source: 0}
    parent = {source: None}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v in graph.neighbors(u):
            if v not in dist:
                dist[v] = dist[u] + 1
                parent[v] = u
                queue.append(v)
    return dist, parent


def path_to(parent: dict, target: Node) -> list:
    """Return the path from the root to target, following parent links.

    None marks the root, so None can't be a node.
    """
    if target not in parent:
        raise KeyError(f"{target!r} is not reachable")
    path = []
    node = target
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


@dataclass
class DFSResult:
    """What a depth-first search records about each node it reaches."""

    discovered: dict = field(default_factory=dict)
    finished: dict = field(default_factory=dict)
    parent: dict = field(default_factory=dict)
    preorder: list = field(default_factory=list)
    postorder: list = field(default_factory=list)


def dfs(graph: Graph, sources: Iterable[Node] | None = None) -> DFSResult:
    """Depth-first search with an explicit stack instead of recursion.

    Starts a tree from each undiscovered node of sources (default: all
    nodes, in the order added). Times share one clock that starts at 1.
    """
    result = DFSResult()
    clock = 0
    for root in graph.nodes() if sources is None else sources:
        if root in result.discovered:
            continue
        clock += 1
        result.discovered[root] = clock
        result.parent[root] = None
        result.preorder.append(root)
        # A frame is a node and an iterator over its untried
        # neighbors.
        stack = [(root, iter(graph.neighbors(root)))]
        while stack:
            u, untried = stack[-1]
            for v in untried:
                if v not in result.discovered:
                    clock += 1
                    result.discovered[v] = clock
                    result.parent[v] = u
                    result.preorder.append(v)
                    stack.append((v, iter(graph.neighbors(v))))
                    break
            else:
                stack.pop()
                clock += 1
                result.finished[u] = clock
                result.postorder.append(u)
    return result


def components(graph: Graph) -> list[set]:
    """Return the connected components as sets, largest first.

    Directions are ignored, so a directed graph gives weak components.
    """
    seen = set()
    parts = []
    for start in graph:
        if start in seen:
            continue
        seen.add(start)
        part = {start}
        queue = deque([start])
        while queue:
            u = queue.popleft()
            around = graph.neighbors(u)
            if graph.directed:
                around += graph.predecessors(u)
            for v in around:
                if v not in seen:
                    seen.add(v)
                    part.add(v)
                    queue.append(v)
        parts.append(part)
    parts.sort(key=len, reverse=True)
    return parts


def find_cycle(graph: Graph) -> list | None:
    """Return one cycle, such as [a, b, c, a], or None if there is none."""
    parent: dict = {}
    # the nodes on the current path from the root
    on_path = set()
    for root in graph:
        if root in parent:
            continue
        parent[root] = None
        on_path.add(root)
        stack = [(root, iter(graph.neighbors(root)))]
        while stack:
            u, untried = stack[-1]
            for v in untried:
                if v not in parent:
                    parent[v] = u
                    on_path.add(v)
                    stack.append((v, iter(graph.neighbors(v))))
                    break
                # A back edge closes a cycle; in an undirected
                # graph, the edge
                # back to u's own parent doesn't count.
                if v in on_path and (graph.directed or v != parent[u]):
                    cycle = [u]
                    while cycle[-1] != v:
                        cycle.append(parent[cycle[-1]])
                    cycle.reverse()
                    cycle.append(v)
                    return cycle
            else:
                stack.pop()
                on_path.discard(u)
    return None


class CycleError(ValueError):
    """Raised when a graph that must be acyclic has a cycle (args[1])."""

    def __init__(self, message: str, cycle: list) -> None:
        super().__init__(message, cycle)
        self.cycle = cycle


def topological_order(graph: Graph) -> list:
    """Return the nodes so that every edge u -> v has u before v (Kahn, 1962).

    Ready nodes are taken first in, first out. Raises CycleError if there
    is a cycle.
    """
    if not graph.directed:
        raise ValueError("a topological order needs a directed graph")
    waiting = {v: graph.in_degree(v) for v in graph}
    ready = deque(v for v, count in waiting.items() if count == 0)
    order = []
    while ready:
        u = ready.popleft()
        order.append(u)
        for v in graph.neighbors(u):
            waiting[v] -= 1
            if waiting[v] == 0:
                ready.append(v)
    if len(order) < len(graph):
        cycle = find_cycle(graph)
        raise CycleError("graph has a cycle: " + " -> ".join(map(str, cycle)), cycle)
    return order


def dijkstra(graph: Graph, source: Node) -> tuple[dict, dict]:
    """Cheapest-path costs from source (Dijkstra, 1959); weights must be >= 0.

    Returns (dist, parent) like bfs, with dist[v] the least total weight.
    """
    for u, v, w in graph.edges():
        if w < 0:
            raise ValueError(f"negative weight {w} on edge {u!r}-{v!r}")
    if source not in graph:
        raise KeyError(f"unknown node {source!r}")
    dist = {source: 0}
    parent = {source: None}
    settled = set()
    # The counter breaks ties between equal costs, so nodes are
    # never compared.
    heap = [(0, 0, source)]
    pushes = 1
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in settled:
            continue
        settled.add(u)
        for v, w in graph.out_edges(u):
            if v not in dist or d + w < dist[v]:
                dist[v] = d + w
                parent[v] = u
                heapq.heappush(heap, (d + w, pushes, v))
                pushes += 1
    return dist, parent


def shortest_path(graph: Graph, source: Node, target: Node) -> tuple[float, list]:
    """Return (cost, path) for a cheapest path from source to target."""
    dist, parent = dijkstra(graph, source)
    if target not in dist:
        raise KeyError(f"{target!r} is not reachable from {source!r}")
    return dist[target], path_to(parent, target)


class UnionFind:
    """Disjoint sets with union by rank and path compression."""

    def __init__(self, items: Iterable[Node] = ()) -> None:
        self._parent: dict[Node, Node] = {}
        self._rank: dict[Node, int] = {}
        self.n_sets = 0
        for item in items:
            self.add(item)

    def add(self, item: Node) -> None:
        """Add item as a set of its own; adding an existing item does nothing."""
        if item not in self._parent:
            self._parent[item] = item
            self._rank[item] = 0
            self.n_sets += 1

    def find(self, item: Node) -> Node:
        """Return the representative of item's set, shortening the path to it."""
        if item not in self._parent:
            raise KeyError(f"unknown item {item!r}")
        root = item
        while self._parent[root] != root:
            root = self._parent[root]
        while item != root:
            next_item = self._parent[item]
            self._parent[item] = root
            item = next_item
        return root

    def union(self, a: Node, b: Node) -> bool:
        """Merge the sets holding a and b; return False if they were one set."""
        root_a, root_b = self.find(a), self.find(b)
        if root_a == root_b:
            return False
        if self._rank[root_a] < self._rank[root_b]:
            root_a, root_b = root_b, root_a
        # the shorter tree goes under the taller
        self._parent[root_b] = root_a
        if self._rank[root_a] == self._rank[root_b]:
            self._rank[root_a] += 1
        self.n_sets -= 1
        return True

    def connected(self, a: Node, b: Node) -> bool:
        """Return True if a and b are in the same set."""
        return self.find(a) == self.find(b)

    def __len__(self) -> int:
        return len(self._parent)

    def __contains__(self, item: object) -> bool:
        return item in self._parent


def kruskal(graph: Graph) -> list[tuple[Node, Node, float]]:
    """Return a minimum spanning forest's edges, in the order chosen (Kruskal, 1956).

    An edge is kept unless its ends are already connected.
    """
    if graph.directed:
        raise ValueError("kruskal needs an undirected graph")
    sets = UnionFind(graph)
    tree = []
    for u, v, w in sorted(graph.edges(), key=lambda edge: edge[2]):
        if sets.union(u, v):
            tree.append((u, v, w))
            if len(tree) == len(graph) - 1:
                break
    return tree
