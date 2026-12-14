"""Road network (graph) for VitaWay: loading, validation and helper functions.

This module only describes the map. It contains no search algorithm, so
Dijkstra, A* and the ML model can use it without depending on where the data
came from. To use another area, provide another JSON file with the same layout.

Data layout returned by load_road_network():

    graph = {"N1": {"N2": {"distance_km": 1.8,
                           "traffic_level": 2,          # 1=low, 2=medium, 3=high
                           "estimated_transportation_cost": 10.0}}}
    nodes = {"N1": {"name": "...", "latitude": 30.0, "longitude": 31.0}}

IMPORTANT (Version 1): distances, traffic levels and transportation costs are
manually estimated values. They are NOT live traffic data or real prices.
Transportation cost is separate from travel time.
"""

import json
import math
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EARTH_RADIUS_KM = 6371.0088  # mean radius of the Earth

NODE_FIELDS = ("name", "latitude", "longitude")
EDGE_FIELDS = ("distance_km", "traffic_level", "estimated_transportation_cost")
TRAFFIC_LEVELS = (1, 2, 3)


def haversine_km(lat1, lon1, lat2, lon2):
    """Return the straight-line (great-circle) distance in km between two points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def load_road_network(filepath="data/roads.json"):
    """Load the JSON file, build an undirected graph and validate it.

    Each road is written once in the file's "edges" list and added here in both
    directions, so the two directions always carry the same values.

    Returns (graph, nodes). Raises ValueError if the data is invalid.
    """
    path = Path(filepath)
    if not path.is_absolute() and not path.exists():
        path = PROJECT_ROOT / path  # lets the program run from any folder

    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    if (not isinstance(data, dict)
            or not isinstance(data.get("nodes"), list)
            or not isinstance(data.get("edges"), list)):
        raise ValueError('Road file must contain a "nodes" list and an "edges" list.')

    nodes = _read_nodes(data["nodes"])
    graph = _build_graph(nodes, data["edges"])
    validate_road_network(graph, nodes)
    return graph, nodes


def validate_road_network(graph, nodes):
    """Check the graph and nodes. Raises ValueError on the first problem found."""
    if not isinstance(nodes, dict) or not nodes:
        raise ValueError("nodes must be a non-empty dictionary.")
    if not isinstance(graph, dict):
        raise ValueError("graph must be a dictionary.")

    for node_id, node in nodes.items():
        _validate_node(node_id, node)
        if node_id not in graph:
            raise ValueError(f"Node {node_id} has no entry in the graph.")

    for start, neighbors in graph.items():
        if start not in nodes:
            raise ValueError(f"Graph node {start} has no coordinates in nodes.")
        for end in neighbors:
            _validate_edge(graph, nodes, start, end)


def get_neighbors(graph, node_id):
    """Return {neighbor_id: edge_attributes} for a node ({} if it is isolated)."""
    if node_id not in graph:
        raise ValueError(f"Unknown node id: {node_id}")
    return graph[node_id]


def get_node_coordinates(nodes, node_id):
    """Return (latitude, longitude) of a node."""
    if node_id not in nodes:
        raise ValueError(f"Unknown node id: {node_id}")
    return nodes[node_id]["latitude"], nodes[node_id]["longitude"]


def get_edge(graph, from_node, to_node):
    """Return the attributes of the road between two nodes, or None if there is none."""
    return graph.get(from_node, {}).get(to_node)


def get_all_node_ids(nodes):
    """Return every node id, in the order they appear in the data file."""
    return list(nodes)


# ---------- small private helpers ----------

def _read_nodes(items):
    """Turn the file's list of nodes into {node_id: node}."""
    nodes = {}
    for item in items:
        node_id = item.get("id") if isinstance(item, dict) else None
        if not isinstance(node_id, str) or not node_id.strip():
            raise ValueError(f'Every node needs a text "id": {item}')
        if node_id in nodes:
            raise ValueError(f"Duplicate node id: {node_id}")
        nodes[node_id] = _copy_fields(item, NODE_FIELDS)
    return nodes


def _build_graph(nodes, edges):
    """Build the adjacency list, adding every road in both directions."""
    # Every node gets an entry, even an isolated one with no roads.
    graph = {node_id: {} for node_id in nodes}

    for edge in edges:
        if not isinstance(edge, dict) or "from" not in edge or "to" not in edge:
            raise ValueError(f'Every edge needs "from" and "to": {edge}')
        start, end = edge["from"], edge["to"]
        for node_id in (start, end):
            if not isinstance(node_id, str) or node_id not in nodes:
                raise ValueError(f"Edge {start}-{end} uses an unknown node: {node_id}")
        if end in graph[start]:
            raise ValueError(f"Edge {start}-{end} is listed more than once.")

        attributes = _copy_fields(edge, EDGE_FIELDS)
        graph[start][end] = dict(attributes)
        graph[end][start] = dict(attributes)
    return graph


def _validate_node(node_id, node):
    _require_fields(node, NODE_FIELDS, f"Node {node_id}")
    if not isinstance(node["name"], str) or not node["name"].strip():
        raise ValueError(f"Node {node_id}: name must be non-empty text.")
    for key, limit in (("latitude", 90), ("longitude", 180)):
        value = node[key]
        if not _is_number(value) or not -limit <= value <= limit:
            raise ValueError(f"Node {node_id}: bad {key} {value!r}")


def _validate_edge(graph, nodes, start, end):
    """Check one direction of one road."""
    label = f"Edge {start}-{end}"
    if end not in nodes:
        raise ValueError(f"{label}: unknown node {end}")
    if start == end:
        raise ValueError(f"{label}: a road cannot connect a node to itself.")
    edge = graph[start][end]
    _require_fields(edge, EDGE_FIELDS, label)
    _validate_edge_values(edge, label)

    reverse = graph.get(end, {}).get(start)
    if reverse is None or any(reverse.get(key) != edge[key] for key in EDGE_FIELDS):
        raise ValueError(f"{label}: the two directions are not identical (undirected graph).")

    # A road can never be shorter than the straight line between its ends.
    # A* relies on this so that its Haversine heuristic never overestimates.
    straight = haversine_km(*get_node_coordinates(nodes, start),
                            *get_node_coordinates(nodes, end))
    if edge["distance_km"] < straight:
        raise ValueError(
            f"{label}: distance_km {edge['distance_km']} is shorter than the "
            f"straight-line distance {straight:.3f} km"
        )


def _validate_edge_values(edge, label):
    distance = edge["distance_km"]
    traffic = edge["traffic_level"]
    cost = edge["estimated_transportation_cost"]
    if not _is_number(distance) or distance <= 0:
        raise ValueError(f"{label}: distance_km must be > 0, got {distance!r}")
    if type(traffic) is not int or traffic not in TRAFFIC_LEVELS:
        raise ValueError(f"{label}: traffic_level must be 1, 2 or 3, got {traffic!r}")
    if not _is_number(cost) or cost < 0:
        raise ValueError(f"{label}: estimated_transportation_cost must be >= 0, got {cost!r}")


def _copy_fields(item, fields):
    """Copy the wanted fields that exist; whole numbers become floats where needed."""
    result = {}
    for key in fields:
        if key in item:
            value = item[key]
            if key not in ("name", "traffic_level") and type(value) is int:
                value = float(value)
            result[key] = value
    return result


def _require_fields(item, fields, label):
    if not isinstance(item, dict):
        raise ValueError(f"{label} must be a dictionary.")
    missing = [key for key in fields if key not in item]
    if missing:
        raise ValueError(f"{label} is missing field(s): {', '.join(missing)}")


def _is_number(value):
    """True for a finite int or float (True/False do not count as numbers)."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))
