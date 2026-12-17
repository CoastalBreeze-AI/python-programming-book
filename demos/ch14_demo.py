"""Chapter 14 demonstrations: Listings 14.5, 14.6, 14.7, 14.11, 14.14, 14.21.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch14_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 14.5 ----
from tinykit.data import make_network
from tinykit.graph import Graph, bfs, path_to

nodes, edges = make_network()
net = Graph.from_edges(edges)
dist, parent = bfs(net, "ORIGIN")

levels = {}
for city, hops in dist.items():
    levels.setdefault(hops, []).append(city)
for hops, cities in levels.items():
    print(f"level {hops}: {', '.join(cities)}")
print("fewest hops to SEA:", " -> ".join(path_to(parent, "SEA")))


# ---- Listing 14.6 ----
adj = {"A": ["B", "C"], "B": ["A", "D"], "C": ["A", "D"],
       "D": ["B", "C", "E"], "E": ["D"]}


def dfs_recursive(adj, root):
    """Depth-first search from root; return discovery and finish times."""
    discovered, finished = {}, {}
    clock = 0

    def visit(u):
        nonlocal clock
        clock += 1
        discovered[u] = clock
        for v in adj[u]:
            if v not in discovered:
                visit(v)
        clock += 1
        finished[u] = clock

    visit(root)
    return discovered, finished


discovered, finished = dfs_recursive(adj, "A")
for node in discovered:
    print(f"{node}: discovered {discovered[node]:2}, finished {finished[node]:2}")


# ---- Listing 14.7 ----
import sys

from tinykit.graph import Graph, dfs

# 0-1-2-...-5000
chain = Graph.from_edges((i, i + 1) for i in range(5000))


def visit(graph, u, seen):
    seen.add(u)
    for v in graph.neighbors(u):
        if v not in seen:
            visit(graph, v, seen)


print("recursion limit:", sys.getrecursionlimit())
print("iterative dfs reached", len(dfs(chain, [0]).preorder), "nodes")
try:
    visit(chain, 0, set())
except RecursionError as error:
    print("recursive visit failed:", error)


# ---- Listing 14.11 ----
from tinykit.graph import Graph, dfs, topological_order

courses = Graph.from_edges([
    ("intro", "data structures"), ("intro", "discrete math"),
    ("data structures", "algorithms"), ("discrete math", "algorithms"),
    ("data structures", "databases"), ("algorithms", "compilers"),
    ("discrete math", "theory"), ("statistics", "machine learning"),
    ("algorithms", "machine learning"),
], directed=True)

print("Kahn:", ", ".join(topological_order(courses)))
print("DFS: ", ", ".join(reversed(dfs(courses).postorder)))


# ---- Listing 14.14 ----
import heapq

from tinykit.graph import Graph

roads = Graph.from_edges([("S", "A", 4), ("S", "B", 1), ("B", "A", 2),
                          ("A", "T", 1), ("B", "T", 5)])


def dijkstra_trace(graph, source):
    dist, settled = {source: 0}, set()
    heap, pushes = [(0, 0, source)], 1
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in settled:
            print(f"pop {u} at {d}: stale, skip")
            continue
        settled.add(u)
        print(f"pop {u} at {d}: settled")
        for v, w in graph.out_edges(u):
            if v not in dist or d + w < dist[v]:
                print(f"    {v}: {dist.get(v, 'inf')} -> {d + w}")
                dist[v] = d + w
                heapq.heappush(heap, (d + w, pushes, v))
                pushes += 1
    return dist


print(dijkstra_trace(roads, "S"))


# ---- Listing 14.21 ----
import math
import random


class RankedSets:
    """Union by rank, with path compression optional, counting the links followed."""

    def __init__(self, n, compress):
        self.parent, self.rank = list(range(n)), [0] * n
        self.compress, self.steps = compress, 0

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
            self.steps += 1
        if self.compress:
            while x != root:
                next_x = self.parent[x]
                self.parent[x] = root
                x = next_x
        return root

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            if self.rank[a] < self.rank[b]:
                a, b = b, a
            self.parent[b] = a
            self.rank[a] += self.rank[a] == self.rank[b]

    def height(self):
        def depth(x):
            d = 0
            while self.parent[x] != x:
                x, d = self.parent[x], d + 1
            return d
        return max(depth(x) for x in range(len(self.parent)))


print("      n  log2 n | worst-case height | random: height  steps/find  "
      "with compression")
for k in (10, 13, 16):
    n = 2 ** k
    worst = RankedSets(n, compress=False)
    size = 1
    # join equal-height trees, which is the worst case for rank
    while size < n:
        for i in range(0, n, 2 * size):
            worst.union(i, i + size)
        size *= 2
    rng = random.Random(k)
    ops = [(rng.randrange(n), rng.randrange(n)) for _ in range(4 * n)]
    plain, squeezed = RankedSets(n, False), RankedSets(n, True)
    for sets in (plain, squeezed):
        for a, b in ops:
            sets.union(a, b)
            sets.find(a)
    print(f"{n:7} {math.log2(n):7.0f} | {worst.height():17} | {plain.height():14}"
          f"  {plain.steps / (12 * n):10.2f}  {squeezed.steps / (12 * n):16.2f}")
