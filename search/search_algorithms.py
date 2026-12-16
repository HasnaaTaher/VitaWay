"""Manual search algorithms used by VitaWay."""

import heapq
import math

from search.heuristics import heuristic


def a_star(graph, start_node, goal_node, nodes, stats=None):
    """Find the minimum predicted-travel-time path using manual A* and heapq.

    Returns (path, total_time_minutes). If the goal is unreachable, returns
    (None, math.inf). Edge cost is the ML-predicted `weight` in minutes.

    Optional `stats`: pass an empty dict and it will be filled with
    {"expanded_nodes": n} (used by the interface/evaluation; does not change
    the search itself).
    """
    if start_node not in graph:
        raise ValueError(f"Unknown start node: {start_node}")
    if goal_node not in graph:
        raise ValueError(f"Unknown goal node: {goal_node}")
    if start_node not in nodes or goal_node not in nodes:
        raise ValueError("Start and goal nodes must have geographic coordinates.")

    if start_node == goal_node:
        if stats is not None:
            stats["expanded_nodes"] = 0
        return [start_node], 0.0

    expanded = 0

    open_heap = []
    g_score = {start_node: 0.0}
    came_from = {}
    start_h = heuristic(start_node, goal_node, nodes, graph)
    heapq.heappush(open_heap, (start_h, 0.0, start_node))

    while open_heap:
        f_score, queued_g, current = heapq.heappop(open_heap)

        # Ignore outdated heap entries after a better path was discovered.
        if queued_g > g_score.get(current, math.inf):
            continue

        expanded += 1

        if current == goal_node:
            path = _reconstruct_path(came_from, current)
            if stats is not None:
                stats["expanded_nodes"] = expanded
            return path, g_score[current]

        for neighbor, edge in graph.get(current, {}).items():
            if not isinstance(edge, dict):
                raise ValueError(f"Edge {current}-{neighbor} must be a dictionary.")
            weight = edge.get("weight", edge.get("predicted_time"))
            if (not isinstance(weight, (int, float)) or isinstance(weight, bool)
                    or not math.isfinite(weight) or weight < 0):
                raise ValueError(f"Edge {current}-{neighbor} has invalid weight: {weight!r}")

            tentative_g = g_score[current] + float(weight)
            if tentative_g < g_score.get(neighbor, math.inf):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                h_score = heuristic(neighbor, goal_node, nodes, graph)
                heapq.heappush(open_heap, (tentative_g + h_score, tentative_g, neighbor))

    if stats is not None:
        stats["expanded_nodes"] = expanded
    return None, math.inf


def _reconstruct_path(came_from, current):
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path
