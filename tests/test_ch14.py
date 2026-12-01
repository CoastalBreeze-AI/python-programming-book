"""Tests for tinykit/graph.py (Chapter 14)."""

import graphlib
import itertools
import random
import unittest

from tinykit.data import make_company, make_network, referral_edges
from tinykit.graph import (CycleError, Graph, UnionFind, bfs, components, dfs,
                           dijkstra, find_cycle, kruskal, path_to, shortest_path,
                           topological_order)


def random_graph(rng, n, p, directed, lo=0, hi=20):
    """A random graph on nodes 0..n-1 with integer weights in [lo, hi]."""
    graph = Graph(directed)
    for node in range(n):
        graph.add_node(node)
    for u, v in itertools.permutations(range(n), 2):
        if (directed or u < v) and rng.random() < p:
            graph.add_edge(u, v, rng.randint(lo, hi))
    return graph


def bellman_ford(graph, source):
    """Reference shortest-path costs: relax every edge len(graph) - 1 times."""
    dist = {source: 0}
    arcs = [(u, v, w) for u, v, w in graph.edges()]
    if not graph.directed:
        arcs += [(v, u, w) for u, v, w in arcs]
    for _ in range(len(graph) - 1):
        for u, v, w in arcs:
            if u in dist and (v not in dist or dist[u] + w < dist[v]):
                dist[v] = dist[u] + w
    return dist


def path_cost(graph, path):
    return sum(graph.weight(u, v) for u, v in itertools.pairwise(path))


class TestGraph(unittest.TestCase):
    def test_undirected_edges_go_both_ways(self):
        g = Graph.from_edges([("a", "b", 3), ("b", "c", 4)])
        self.assertTrue(g.has_edge("b", "a"))
        self.assertEqual(g.weight("c", "b"), 4)
        self.assertEqual(g.edges(), [("a", "b", 3), ("b", "c", 4)])
        self.assertEqual(g.degree("b"), 2)
        self.assertEqual(len(g), 3)

    def test_directed_degrees(self):
        g = Graph.from_edges([("a", "b"), ("a", "c"), ("c", "b")], directed=True)
        self.assertFalse(g.has_edge("b", "a"))
        self.assertEqual(g.degree("a"), 2)
        self.assertEqual(g.in_degree("b"), 2)
        self.assertEqual(g.predecessors("b"), ["a", "c"])

    def test_handshake(self):
        nodes, edges = make_network()
        g = Graph.from_edges(edges)
        self.assertEqual(sum(g.degree(v) for v in g), 2 * len(g.edges()))
        self.assertEqual(len(g), len(nodes))

    def test_remove_node_and_edge(self):
        g = Graph.from_edges([("a", "b"), ("b", "c"), ("c", "a"), ("c", "c")])
        g.remove_node("c")
        self.assertEqual(g.edges(), [("a", "b", 1)])
        with self.assertRaises(KeyError):
            g.remove_edge("a", "c")
        d = Graph.from_edges([("a", "b"), ("c", "a")], directed=True)
        d.remove_node("a")
        self.assertEqual(d.edges(), [])
        self.assertEqual(d.in_degree("b"), 0)

    def test_copy_is_independent(self):
        g = Graph.from_edges([("a", "b", 2)])
        twin = g.copy()
        twin.remove_edge("a", "b")
        self.assertTrue(g.has_edge("a", "b"))


class TestSearch(unittest.TestCase):
    def setUp(self):
        nodes, edges = make_network()
        self.net = Graph.from_edges(edges)

    def test_bfs_levels(self):
        dist, parent = bfs(self.net, "ORIGIN")
        self.assertEqual(len(dist), 13)
        self.assertEqual(dist["IAD"], 1)
        self.assertEqual(path_to(parent, "ORIGIN"), ["ORIGIN"])
        for v, d in dist.items():
            self.assertEqual(len(path_to(parent, v)) - 1, d)

    def test_bfs_matches_unit_weight_dijkstra(self):
        rng = random.Random(14)
        for _ in range(20):
            g = random_graph(rng, 15, 0.2, directed=True, lo=1, hi=1)
            self.assertEqual(bfs(g, 0)[0], dijkstra(g, 0)[0])

    def test_dfs_times_nest(self):
        result = dfs(self.net)
        times = sorted(list(result.discovered.values())
                       + list(result.finished.values()))
        self.assertEqual(times, list(range(1, 2 * len(self.net) + 1)))
        for v, p in result.parent.items():
            if p is not None:
                self.assertLess(result.discovered[p], result.discovered[v])
                self.assertLess(result.finished[v], result.finished[p])

    def test_dfs_handles_a_long_path(self):
        g = Graph.from_edges((i, i + 1) for i in range(50_000))
        self.assertEqual(len(dfs(g, [0]).preorder), 50_001)

    def test_components(self):
        g = Graph.from_edges([(1, 2), (3, 4), (4, 5)])
        g.add_node(6)
        self.assertEqual(components(g), [{3, 4, 5}, {1, 2}, {6}])
        broken = self.net.copy()
        for v in broken.neighbors("DEN"):
            broken.remove_edge("DEN", v)
        self.assertEqual([len(c) for c in components(broken)], [12, 1])

    def test_find_cycle(self):
        self.assertIsNone(find_cycle(Graph.from_edges([(1, 2), (2, 3)])))
        cycle = find_cycle(Graph.from_edges([(1, 2), (2, 3), (3, 1)]))
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(len(cycle), 4)
        d = Graph.from_edges([("a", "b"), ("b", "c"), ("c", "a")], directed=True)
        cycle = find_cycle(d)
        for u, v in itertools.pairwise(cycle):
            self.assertTrue(d.has_edge(u, v))
        self.assertIsNone(find_cycle(Graph.from_edges([(1, 2), (1, 3), (2, 3)],
                                                      directed=True)))
        self.assertEqual(find_cycle(Graph.from_edges([("x", "x")])), ["x", "x"])

    def test_referral_graph_is_a_forest(self):
        r = Graph.from_edges(referral_edges(make_company()), directed=True)
        self.assertIsNone(find_cycle(r))
        self.assertEqual(len(components(r)), len(r) - len(r.edges()))
        self.assertTrue(all(r.in_degree(v) <= 1 for v in r))


class TestTopologicalOrder(unittest.TestCase):
    def assert_valid_order(self, graph, order):
        self.assertEqual(sorted(order), sorted(graph.nodes()))
        position = {v: i for i, v in enumerate(order)}
        for u, v, _ in graph.edges():
            self.assertLess(position[u], position[v])

    def test_agrees_with_graphlib(self):
        rng = random.Random(1962)
        for _ in range(30):
            g = Graph(directed=True)
            for v in range(20):
                g.add_node(v)
            for u, v in itertools.combinations(rng.sample(range(20), 20), 2):
                if rng.random() < 0.15:
                    g.add_edge(u, v)
            order = topological_order(g)
            self.assert_valid_order(g, order)
            sorter = graphlib.TopologicalSorter({v: g.predecessors(v) for v in g})
            self.assert_valid_order(g, list(sorter.static_order()))

    def test_cycle_raises(self):
        g = Graph.from_edges([("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")],
                             directed=True)
        with self.assertRaises(CycleError) as caught:
            topological_order(g)
        self.assertEqual(caught.exception.cycle[0], caught.exception.cycle[-1])
        self.assertIsInstance(caught.exception, ValueError)
        sorter = graphlib.TopologicalSorter({v: g.predecessors(v) for v in g})
        with self.assertRaises(graphlib.CycleError):
            list(sorter.static_order())

    def test_undirected_rejected(self):
        with self.assertRaises(ValueError):
            topological_order(Graph.from_edges([(1, 2)]))


class TestDijkstra(unittest.TestCase):
    def test_network(self):
        nodes, edges = make_network()
        g = Graph.from_edges(edges)
        cost, path = shortest_path(g, "ORIGIN", "SEA")
        self.assertEqual(cost, 49)
        self.assertEqual(path_cost(g, path), cost)
        self.assertEqual(dijkstra(g, "ORIGIN")[0], bellman_ford(g, "ORIGIN"))

    def test_against_bellman_ford(self):
        rng = random.Random(1959)
        for trial in range(60):
            directed = trial % 2 == 0
            g = random_graph(rng, 12, 0.25, directed)
            dist, parent = dijkstra(g, 0)
            self.assertEqual(dist, bellman_ford(g, 0))
            for v in dist:
                self.assertEqual(path_cost(g, path_to(parent, v)), dist[v])

    def test_against_brute_force(self):
        rng = random.Random(56)
        g = random_graph(rng, 7, 0.5, directed=True)
        dist = dijkstra(g, 0)[0]
        for target in range(1, 7):
            best = None
            for k in range(0, 6):
                for middle in itertools.permutations(range(1, 7), k):
                    if target in middle:
                        continue
                    path = [0, *middle, target]
                    if all(g.has_edge(u, v) for u, v in itertools.pairwise(path)):
                        cost = path_cost(g, path)
                        best = cost if best is None else min(best, cost)
            self.assertEqual(dist.get(target), best)

    def test_errors(self):
        g = Graph.from_edges([("a", "b", -1)], directed=True)
        with self.assertRaises(ValueError):
            dijkstra(g, "a")
        g = Graph.from_edges([("a", "b", 1)], directed=True)
        with self.assertRaises(KeyError):
            shortest_path(g, "b", "a")
        with self.assertRaises(KeyError):
            dijkstra(g, "z")


class TestUnionFindAndKruskal(unittest.TestCase):
    def test_union_find(self):
        sets = UnionFind("abcde")
        self.assertTrue(sets.union("a", "b"))
        self.assertTrue(sets.union("c", "d"))
        self.assertFalse(sets.union("b", "a"))
        self.assertTrue(sets.union("b", "d"))
        self.assertTrue(sets.connected("a", "c"))
        self.assertFalse(sets.connected("a", "e"))
        self.assertEqual(sets.n_sets, 2)
        self.assertEqual(len(sets), 5)
        with self.assertRaises(KeyError):
            sets.find("z")

    def test_union_find_matches_components(self):
        rng = random.Random(1975)
        g = random_graph(rng, 40, 0.04, directed=False)
        sets = UnionFind(g)
        for u, v, _ in g.edges():
            sets.union(u, v)
        self.assertEqual(sets.n_sets, len(components(g)))

    def test_kruskal_network(self):
        nodes, edges = make_network()
        tree = kruskal(Graph.from_edges(edges))
        self.assertEqual(len(tree), 12)
        self.assertEqual(sum(w for _, _, w in tree), 122)

    def test_kruskal_against_brute_force(self):
        rng = random.Random(1956)
        for _ in range(10):
            g = random_graph(rng, 6, 0.6, directed=False, lo=1, hi=9)
            tree = kruskal(g)
            n_parts = len(components(g))
            self.assertEqual(len(tree), len(g) - n_parts)
            best = None
            for subset in itertools.combinations(g.edges(), len(g) - n_parts):
                sets = UnionFind(g)
                if all(sets.union(u, v) for u, v, _ in subset):
                    cost = sum(w for _, _, w in subset)
                    best = cost if best is None else min(best, cost)
            self.assertEqual(sum(w for _, _, w in tree), best)


if __name__ == "__main__":
    unittest.main()
