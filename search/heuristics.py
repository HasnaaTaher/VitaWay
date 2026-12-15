"""Admissible travel-time heuristics for VitaWay's weighted road graph."""

import math

from road_network.road_network import haversine_km


def minimum_time_per_km(graph):
    """Find the smallest predicted minutes/km ratio among valid graph edges.

    This scale factor makes straight-line geographic distance a lower bound
    on route travel time, provided edge distances are >= their Haversine
    distances and edge weights are non-negative predicted minutes.
    """
    ratios = []
    for from_node, neighbors in graph.items():
        for to_node, edge in neighbors.items():
            if not isinstance(edge, dict):
                raise ValueError(f"Edge {from_node}-{to_node} must be a dictionary.")
            distance = edge.get("distance_km")
            weight = edge.get("weight", edge.get("predicted_time"))
            if not _valid_number(distance) or distance <= 0:
                raise ValueError(f"Edge {from_node}-{to_node} has invalid distance_km.")
            if not _valid_number(weight) or weight < 0:
                raise ValueError(f"Edge {from_node}-{to_node} has invalid predicted time/weight.")
            ratios.append(float(weight) / float(distance))

    if not ratios:
        return 0.0
    return min(ratios)


def heuristic(node, goal, nodes, graph):
    """Estimate remaining travel time (minutes) using Haversine distance.

    h(n) = HaversineDistance(n, goal) * minimum predicted minutes/km.
    For positive edge weights this is typically non-zero, and is admissible
    under the graph-distance and non-negative-weight assumptions documented
    in minimum_time_per_km().
    """
    if node not in nodes:
        raise ValueError(f"Unknown node coordinates: {node}")
    if goal not in nodes:
        raise ValueError(f"Unknown goal coordinates: {goal}")

    scale = minimum_time_per_km(graph)
    distance_km = haversine_km(
        nodes[node]["latitude"], nodes[node]["longitude"],
        nodes[goal]["latitude"], nodes[goal]["longitude"],
    )
    estimate = distance_km * scale
    return float(estimate)


def _valid_number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))
