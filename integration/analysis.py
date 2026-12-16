"""A* evaluation helpers: compares A* with an uninformed baseline (Dijkstra).

Dijkstra is A* with no heuristic. It is used only to check that A* finds the
same minimum cost and to show how many fewer nodes A* needs to expand.
"""

import heapq
import math
from time import perf_counter

from hospital.hospital_database import filter_hospitals
from integration.pipeline import get_weighted_graph, load_resources
from search.search_algorithms import a_star


def dijkstra(graph, start, goal):
    """Return (path, cost, expanded_nodes) using edge['weight']; path is None if unreachable."""
    if start == goal:
        return [start], 0.0, 0
    heap, best, came_from, done = [(0.0, start)], {start: 0.0}, {}, set()
    expanded = 0
    while heap:
        cost, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        expanded += 1
        if node == goal:
            path = [node]
            while node in came_from:
                node = came_from[node]
                path.append(node)
            return path[::-1], cost, expanded
        for neighbor, edge in graph[node].items():
            new_cost = cost + edge["weight"]
            if new_cost < best.get(neighbor, math.inf):
                best[neighbor] = new_cost
                came_from[neighbor] = node
                heapq.heappush(heap, (new_cost, neighbor))
    return None, math.inf, expanded


def compare_algorithms(specialty, start_node, departure):
    """Run A* and Dijkstra to every eligible hospital; return one row per hospital."""
    resources = load_resources()
    nodes = resources["nodes"]
    weighted = get_weighted_graph(departure)
    rows = []
    for hospital in filter_hospitals(resources["hospitals"], specialty, only_available=True):
        goal = hospital["node_id"]

        stats = {}
        began = perf_counter()
        path_a, cost_a = a_star(weighted, start_node, goal, nodes, stats=stats)
        time_a = (perf_counter() - began) * 1000

        began = perf_counter()
        path_d, cost_d, expanded_d = dijkstra(weighted, start_node, goal)
        time_d = (perf_counter() - began) * 1000

        reachable = path_a is not None
        same = (not reachable and path_d is None) or (
            reachable and path_d is not None and math.isclose(cost_a, cost_d, abs_tol=1e-9))
        rows.append({
            "hospital": hospital["name"],
            "reachable": reachable,
            "astar_cost": cost_a if reachable else None,
            "dijkstra_cost": cost_d if path_d is not None else None,
            "same_cost": same,
            "astar_expanded": stats["expanded_nodes"],
            "dijkstra_expanded": expanded_d,
            "astar_ms": time_a,
            "dijkstra_ms": time_d,
        })
    return rows
