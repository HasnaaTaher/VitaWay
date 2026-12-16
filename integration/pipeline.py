"""Integration layer: connects the real VitaWay modules for the interface.

Flow (see the project workflow):
    confirmed specialty + start node + departure time
      -> hospital filtering          (hospital.hospital_database)
      -> ML edge-cost prediction     (machine_learning.edge_cost_integration)
      -> A* from start to each node  (search.search_algorithms)
      -> route time / distance / estimated transportation cost

Nothing here is hard-coded: every route and cost is calculated from
data/roads.json, data/hospitals.csv and the trained model.

This module does not import Streamlit, so it can be tested on its own.
"""

import math
from datetime import datetime
from functools import lru_cache
from time import perf_counter

from hospital.hospital_database import (
    filter_hospitals,
    get_supported_specialties,
    load_hospitals,
)
from road_network.road_network import haversine_km, load_road_network
from search.search_algorithms import a_star

# The ML model was trained with Saturday and Sunday as "weekend"
# (see data/vitaway_travel_time_dataset.csv), so the interface uses the same rule.
WEEKEND_DAYS = (5, 6)

SPECIALTY_LABELS = {"ent": "ENT"}


def format_specialty(specialty):
    """'internal_medicine' -> 'Internal Medicine'."""
    if not isinstance(specialty, str):
        return ""
    return SPECIALTY_LABELS.get(specialty, specialty.replace("_", " ").title())


def day_type(when):
    """'Weekend' or 'Weekday' using the same rule as the ML training data."""
    return "Weekend" if when.weekday() in WEEKEND_DAYS else "Weekday"


# ---------- loading ----------

@lru_cache(maxsize=1)
def load_resources():
    """Load the road graph, nodes and hospitals once and validate them together."""
    graph, nodes = load_road_network()
    hospitals = load_hospitals(valid_node_ids=list(nodes))
    return {
        "graph": graph,
        "nodes": nodes,
        "hospitals": hospitals,
        "specialties": get_supported_specialties(hospitals),
    }


def get_specialties():
    return list(load_resources()["specialties"])


def get_start_options():
    """Return [(node_id, 'N1 - Central Square'), ...] for the location selector."""
    return [(node_id, f"{node_id} — {node['name']}")
            for node_id, node in load_resources()["nodes"].items()]


@lru_cache(maxsize=64)
def _weighted_graph(hour, weekday):
    from machine_learning.edge_cost_integration import add_predicted_edge_weights
    when = datetime(2000, 1, 3 + weekday, hour)  # 3 Jan 2000 was a Monday
    return add_predicted_edge_weights(load_resources()["graph"], when)


def get_weighted_graph(departure):
    """Graph whose edges carry ML-predicted travel time (minutes) as 'weight'."""
    return _weighted_graph(departure.hour, departure.weekday())


# ---------- main entry point ----------

def run_pipeline(specialty, start_node, departure):
    """Filter hospitals, predict edge times, run A* and describe every route.

    Returns a dictionary:
        status: "success" | "no_hospitals" | "no_route" | "error"
        message, specialty, start_node, start_name, departure, day_type
        results:      eligible + reachable hospitals, best first
        unreachable:  eligible hospitals with no road route from the start
        excluded:     hospitals that offer the specialty but are recorded unavailable
        nearest:      the geographically nearest hospital (any specialty), for comparison
    """
    resources = load_resources()
    nodes, hospitals, graph = resources["nodes"], resources["hospitals"], resources["graph"]

    out = {
        "status": "error", "message": "", "specialty": specialty,
        "start_node": start_node, "start_name": None, "departure": departure,
        "day_type": None, "results": [], "unreachable": [], "excluded": [],
        "nearest": None,
    }

    if specialty not in resources["specialties"]:
        out["message"] = "This specialty is not supported by the hospital database."
        return out
    if start_node not in nodes:
        out["message"] = "The starting location is not part of the road network."
        return out
    if not isinstance(departure, datetime):
        out["message"] = "Please provide a valid travel date and time."
        return out

    out["start_name"] = nodes[start_node]["name"]
    out["day_type"] = day_type(departure)

    offering = filter_hospitals(hospitals, specialty, only_available=False)
    eligible = [h for h in offering if h["is_available"]]
    out["excluded"] = [
        {"hospital_id": h["hospital_id"], "hospital_name": h["name"],
         "reason": "Offers this specialty but is recorded as unavailable."}
        for h in offering if not h["is_available"]
    ]
    out["nearest"] = _nearest_hospital(hospitals, nodes[start_node], specialty)

    if not eligible:
        out["status"] = "no_hospitals"
        out["message"] = ("No hospital in the database offers this specialty "
                          "with recorded availability.")
        return out

    weighted = get_weighted_graph(departure)

    for hospital in eligible:
        stats = {}
        began = perf_counter()
        path, total = a_star(weighted, start_node, hospital["node_id"], nodes, stats=stats)
        elapsed_ms = (perf_counter() - began) * 1000

        if path is None or not math.isfinite(total):
            out["unreachable"].append({
                "hospital_id": hospital["hospital_id"],
                "hospital_name": hospital["name"],
                "reason": "No road route from the starting location.",
            })
            continue

        out["results"].append(_describe_route(
            hospital, path, graph, weighted, nodes, stats, elapsed_ms, specialty))

    out["results"].sort(key=lambda r: (r["travel_time_min"], r["transport_cost"]))
    for rank, result in enumerate(out["results"], start=1):
        result["rank"] = rank

    if out["results"]:
        out["status"] = "success"
    else:
        out["status"] = "no_route"
        out["message"] = "Eligible hospitals exist, but none can be reached from this location."
    return out


# ---------- helpers ----------

def _describe_route(hospital, path, graph, weighted, nodes, stats, elapsed_ms, specialty):
    legs, distance, cost, minutes = [], 0.0, 0.0, 0.0
    for a, b in zip(path, path[1:]):
        leg_time = weighted[a][b]["weight"]
        legs.append({
            "From": nodes[a]["name"], "To": nodes[b]["name"],
            "Distance (km)": round(graph[a][b]["distance_km"], 2),
            "Predicted time (min)": round(leg_time, 2),
        })
        distance += graph[a][b]["distance_km"]
        cost += graph[a][b]["estimated_transportation_cost"]
        minutes += leg_time

    return {
        "hospital_id": hospital["hospital_id"],
        "hospital_name": hospital["name"],
        "node_id": hospital["node_id"],
        "specialty": specialty,
        "is_available": hospital["is_available"],
        "travel_time_min": round(minutes, 1),
        "transport_cost": round(cost, 1),
        "distance_km": round(distance, 2),
        "route_nodes": list(path),
        "route_names": [nodes[n]["name"] for n in path],
        "legs": legs,
        "already_there": len(path) == 1,
        "expanded_nodes": stats.get("expanded_nodes", 0),
        "search_time_ms": round(elapsed_ms, 3),
        "rank": None,
    }


def _nearest_hospital(hospitals, start, specialty):
    """Nearest hospital by straight-line distance, whatever its specialty."""
    best = None
    for hospital in hospitals:
        km = haversine_km(start["latitude"], start["longitude"],
                          hospital["latitude"], hospital["longitude"])
        if best is None or km < best[0]:
            best = (km, hospital)
    km, hospital = best
    offers = specialty in hospital["specialties"]
    return {
        "hospital_id": hospital["hospital_id"],
        "hospital_name": hospital["name"],
        "distance_km": round(km, 2),
        "offers_specialty": offers,
        "is_available": hospital["is_available"],
        "eligible": offers and hospital["is_available"],
    }
