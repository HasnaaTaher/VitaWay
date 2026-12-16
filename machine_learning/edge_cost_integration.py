"""Add ML-predicted travel-time weights to every edge in a road graph.

The road_network module provides distance_km and traffic_level. This module
uses the trained model in predict_cost.py to calculate predicted_time (minutes)
and mirrors that value into weight for search algorithms such as A*.
"""

from copy import deepcopy
from datetime import datetime
import math

from machine_learning.predict_cost import predict_travel_time


def add_predicted_edge_weights(graph, departure_time=None):
    """Return a copy of graph with ML travel-time predictions on every edge.

    Args:
        graph: Adjacency list whose edges contain distance_km and traffic_level.
        departure_time: Optional datetime. If omitted, local current time is used.

    Returns:
        A new graph. Each edge contains predicted_time and weight, both in
        predicted minutes. The input graph is not modified.

    Raises:
        ValueError: If an edge has missing/invalid model features or the model
            returns a negative, non-numeric, or non-finite prediction.
    """
    if departure_time is None:
        departure_time = datetime.now()

    if not isinstance(departure_time, datetime):
        raise ValueError("departure_time must be a datetime object.")

    departure_hour = departure_time.hour
    day_of_week = departure_time.weekday()  # Monday=0 ... Sunday=6
    is_weekend = int(day_of_week in (5, 6))

    weighted_graph = deepcopy(graph)

    for from_node, neighbors in weighted_graph.items():
        for to_node, edge in neighbors.items():
            if not isinstance(edge, dict):
                raise ValueError(f"Edge {from_node}-{to_node} must be a dictionary.")

            if "distance_km" not in edge or "traffic_level" not in edge:
                raise ValueError(
                    f"Edge {from_node}-{to_node} must contain distance_km and traffic_level."
                )

            distance_km = edge["distance_km"]
            traffic_level = edge["traffic_level"]

            if (not isinstance(distance_km, (int, float))
                    or isinstance(distance_km, bool)
                    or not math.isfinite(distance_km)
                    or distance_km <= 0):
                raise ValueError(
                    f"Edge {from_node}-{to_node} has invalid distance_km: {distance_km!r}"
                )

            if type(traffic_level) is not int or traffic_level not in (1, 2, 3):
                raise ValueError(
                    f"Edge {from_node}-{to_node} has invalid traffic_level: {traffic_level!r}"
                )

            prediction = predict_travel_time(
                distance_km=distance_km,
                departure_hour=departure_hour,
                day_of_week=day_of_week,
                is_weekend=is_weekend,
                traffic_level=traffic_level,
            )

            if (not isinstance(prediction, (int, float))
                    or isinstance(prediction, bool)
                    or not math.isfinite(prediction)
                    or prediction < 0):
                raise ValueError(
                    f"ML returned an invalid travel-time prediction for edge "
                    f"{from_node}-{to_node}: {prediction!r}"
                )

            prediction = float(prediction)
            edge["predicted_time"] = prediction
            edge["weight"] = prediction

    return weighted_graph
