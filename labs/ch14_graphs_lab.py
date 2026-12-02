"""Chapter 14 lab: Listings 14.17, 14.18, 14.19, 14.20.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch14_graphs_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 14.17 ----
from tinykit.data import make_network
from tinykit.graph import Graph, dijkstra, path_to

nodes, edges = make_network()
net = Graph.from_edges(edges)
dist, parent = dijkstra(net, "ORIGIN")

print("city    ms  route")
for city in sorted(dist, key=dist.get):
    print(f"{city:<6} {dist[city]:>3}  {' -> '.join(path_to(parent, city))}")


# ---- Listing 14.18 ----
from tinykit.data import make_network
from tinykit.graph import Graph, components, dijkstra, kruskal, shortest_path

nodes, edges = make_network()
net = Graph.from_edges(edges)
before = dijkstra(net, "ORIGIN")[0]

failed = net.copy()
failed.remove_node("DEN")  # removes DEN and its four links
print("still connected:", len(components(failed)) == 1)
after = dijkstra(failed, "ORIGIN")[0]
for city in before:
    if city in after and after[city] != before[city]:
        print(f"  {city}: {before[city]} ms -> {after[city]} ms")
cost, route = shortest_path(failed, "ORIGIN", "SEA")
print("route to SEA without DEN:", " -> ".join(route), f"({cost} ms)")

tree = kruskal(net)
print(f"\nall {len(net.edges())} links: {sum(w for _, _, w in net.edges())} ms;",
      f"spanning tree, {len(tree)} links: {sum(w for _, _, w in tree)} ms")
in_tree = dijkstra(Graph.from_edges(tree), "ORIGIN")[0]
worst = max(in_tree, key=lambda city: in_tree[city] - before[city])
print(f"worst detour in the tree: {worst}, {before[worst]} ms -> {in_tree[worst]} ms")


# ---- Listing 14.19 ----
from collections import Counter

from tinykit.data import make_company, referral_edges
from tinykit.graph import Graph, bfs, components, find_cycle

company = make_company()
names = {c["customer_id"]: c["name"] for c in company["customers"]}
refs = Graph.from_edges(referral_edges(company), directed=True)
print(refs, "cycle:", find_cycle(refs))

trees = components(refs)
roots = [v for v in refs if refs.in_degree(v) == 0]
print("referral trees:", len(trees), "roots:", len(roots))
print("tree sizes:", sorted(Counter(len(t) for t in trees).items()))

top = sorted(refs, key=refs.degree, reverse=True)[:3]
for customer in top:
    print(f"top referrer {customer} {names[customer]}: {refs.degree(customer)}")

depths = Counter()
for root in roots:
    for customer, level in bfs(refs, root)[0].items():
        if level > 0:
            depths[level] += 1
print("referred customers by chain depth:", sorted(depths.items()))
[biggest_root] = [v for v in roots if v in trees[0]]
print(f"largest tree: {len(trees[0])} customers, rooted at {biggest_root},",
      f"depth {max(bfs(refs, biggest_root)[0].values())}")


# ---- Listing 14.20 ----
import graphlib

from tinykit.graph import CycleError, Graph, topological_order

needs = {
    "snapshot_db": [],
    "load_customers": ["snapshot_db"],
    "load_subscriptions": ["snapshot_db"],
    "load_tax_rates": [],
    "generate_invoices": ["load_customers", "load_subscriptions"],
    "apply_tax": ["generate_invoices", "load_tax_rates"],
    "charge_cards": ["apply_tax"],
    "email_invoices": ["apply_tax"],
    "reconcile_payments": ["charge_cards"],
    "revenue_report": ["reconcile_payments", "email_invoices"],
}


def job_graph(needs):
    """One edge from each prerequisite to the task that needs it."""
    graph = Graph(directed=True)
    for task, prerequisites in needs.items():
        graph.add_node(task)
        for before in prerequisites:
            graph.add_edge(before, task)
    return graph


def is_topological(graph, order):
    position = {node: i for i, node in enumerate(order)}
    return all(position[u] < position[v] for u, v, _ in graph.edges())


job = job_graph(needs)
order = topological_order(job)
for step, task in enumerate(order, start=1):
    print(f"{step:2}. {task}")
print("valid:", is_topological(job, order),
      "| graphlib's order valid:",
      is_topological(job, graphlib.TopologicalSorter(needs).static_order()))

sorter = graphlib.TopologicalSorter(needs)
sorter.prepare()
stage = 0
while sorter.is_active():
    ready = sorter.get_ready()
    stage += 1
    print(f"stage {stage}: {', '.join(ready)}")
    sorter.done(*ready)

needs["snapshot_db"] = ["revenue_report"]  # a mistake: wait for today's report
for check in (lambda: topological_order(job_graph(needs)),
              lambda: graphlib.TopologicalSorter(needs).prepare()):
    try:
        check()
    except (CycleError, graphlib.CycleError) as error:
        print(type(error).__module__, error.args[1])
