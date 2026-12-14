"""Tests for the road network (graph) and the hospital database.

Run from the project root:
    python -m unittest discover -s tests -v

The "DemoScenario" tests describe the fictional sample data. If you replace the
data with another area, update only those; all other tests still apply.
"""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hospital.hospital_database import (  # noqa: E402
    HOSPITAL_FIELDS,
    filter_hospitals,
    get_hospital_by_id,
    get_supported_specialties,
    load_hospitals,
    validate_hospitals,
)
from road_network.road_network import (  # noqa: E402
    get_all_node_ids,
    get_edge,
    get_neighbors,
    get_node_coordinates,
    haversine_km,
    load_road_network,
    validate_road_network,
)

ROADS_FILE = ROOT / "data" / "roads.json"
HOSPITALS_FILE = ROOT / "data" / "hospitals.csv"

VOCABULARY = {
    "cardiology", "orthopedics", "dermatology", "pediatrics", "neurology",
    "ophthalmology", "ent", "internal_medicine", "general_surgery",
    "gynecology", "urology", "oncology",
}


def reachable_from(graph, start):
    """Plain breadth-first reachability (no costs; this is not a path search)."""
    seen = {start}
    queue = [start]
    for node in queue:  # the queue grows while we walk through it
        for neighbor in graph[node]:
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return seen


def write_temp(test, name, text):
    """Write a temporary file that is deleted after the test."""
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    path = Path(folder.name) / name
    path.write_text(text, encoding="utf-8")
    return path


class DataTestCase(unittest.TestCase):
    """Loads fresh copies of the data for every test."""

    def setUp(self):
        self.graph, self.nodes = load_road_network(ROADS_FILE)
        self.hospitals = load_hospitals(HOSPITALS_FILE, valid_node_ids=self.nodes)


# ---------------------------------------------------------------- road network

class HaversineTests(unittest.TestCase):
    def test_same_point_is_zero(self):
        self.assertEqual(haversine_km(30, 31, 30, 31), 0)

    def test_one_degree_of_latitude(self):
        self.assertAlmostEqual(haversine_km(0, 0, 1, 0), 111.195, places=2)

    def test_symmetric(self):
        self.assertEqual(haversine_km(30, 31, 30.1, 31.2), haversine_km(30.1, 31.2, 30, 31))


class GraphDataTests(DataTestCase):
    def test_node_count(self):
        self.assertTrue(22 <= len(self.nodes) <= 28)
        self.assertEqual(set(self.graph), set(self.nodes))

    def test_node_schema(self):
        for node in self.nodes.values():
            self.assertEqual(set(node), {"name", "latitude", "longitude"})
            self.assertIsInstance(node["latitude"], float)
            self.assertIsInstance(node["longitude"], float)

    def test_edge_schema(self):
        for neighbors in self.graph.values():
            for edge in neighbors.values():
                self.assertEqual(
                    set(edge),
                    {"distance_km", "traffic_level", "estimated_transportation_cost"},
                )
                self.assertIsInstance(edge["distance_km"], float)
                self.assertIsInstance(edge["estimated_transportation_cost"], float)
                self.assertIs(type(edge["traffic_level"]), int)
                self.assertIn(edge["traffic_level"], (1, 2, 3))
                self.assertGreater(edge["distance_km"], 0)
                self.assertGreaterEqual(edge["estimated_transportation_cost"], 0)

    def test_every_edge_is_symmetric(self):
        for start, neighbors in self.graph.items():
            for end, edge in neighbors.items():
                self.assertEqual(self.graph[end][start], edge, f"{start}-{end}")

    def test_directions_are_separate_copies(self):
        start = "N1"
        end = next(iter(self.graph[start]))
        self.assertIsNot(self.graph[start][end], self.graph[end][start])

    def test_distance_never_below_straight_line(self):
        for start, neighbors in self.graph.items():
            for end, edge in neighbors.items():
                straight = haversine_km(*get_node_coordinates(self.nodes, start),
                                        *get_node_coordinates(self.nodes, end))
                self.assertGreaterEqual(edge["distance_km"], straight, f"{start}-{end}")

    def test_road_factor_is_realistic(self):
        for start, neighbors in self.graph.items():
            for end, edge in neighbors.items():
                straight = haversine_km(*get_node_coordinates(self.nodes, start),
                                        *get_node_coordinates(self.nodes, end))
                factor = edge["distance_km"] / straight
                self.assertTrue(1.14 <= factor <= 1.46, f"{start}-{end}: {factor:.3f}")

    def test_file_lists_each_road_once(self):
        with open(ROADS_FILE, encoding="utf-8") as file:
            edges = json.load(file)["edges"]
        pairs = {frozenset((e["from"], e["to"])) for e in edges}
        self.assertEqual(len(pairs), len(edges))
        self.assertEqual(sum(len(n) for n in self.graph.values()), 2 * len(edges))


class GraphHelperTests(DataTestCase):
    def test_get_neighbors(self):
        self.assertIn("N2", get_neighbors(self.graph, "N1"))
        with self.assertRaises(ValueError):
            get_neighbors(self.graph, "N999")

    def test_get_node_coordinates(self):
        latitude, longitude = get_node_coordinates(self.nodes, "N1")
        self.assertEqual((latitude, longitude),
                         (self.nodes["N1"]["latitude"], self.nodes["N1"]["longitude"]))
        with self.assertRaises(ValueError):
            get_node_coordinates(self.nodes, "N999")

    def test_get_edge(self):
        self.assertEqual(get_edge(self.graph, "N1", "N2"), get_edge(self.graph, "N2", "N1"))
        self.assertIsNone(get_edge(self.graph, "N1", "N1"))
        self.assertIsNone(get_edge(self.graph, "N999", "N1"))

    def test_get_all_node_ids(self):
        ids = get_all_node_ids(self.nodes)
        self.assertEqual(len(ids), len(self.nodes))
        self.assertEqual(ids[:3], ["N1", "N2", "N3"])


class GraphValidationTests(DataTestCase):
    """Each test breaks one rule and expects a ValueError."""

    def assert_invalid(self, message):
        with self.assertRaisesRegex(ValueError, message):
            validate_road_network(self.graph, self.nodes)

    def set_both(self, key, value):
        self.graph["N1"]["N2"][key] = value
        self.graph["N2"]["N1"][key] = value

    def test_valid_data_passes(self):
        validate_road_network(self.graph, self.nodes)

    def test_missing_edge_field(self):
        del self.graph["N1"]["N2"]["traffic_level"]
        self.assert_invalid("missing field")

    def test_missing_node_field(self):
        del self.nodes["N1"]["latitude"]
        self.assert_invalid("missing field")

    def test_bad_coordinates(self):
        for bad in (200.0, "30", None, float("nan"), True):
            self.nodes["N1"]["latitude"] = bad
            self.assert_invalid("latitude")

    def test_bad_traffic_level(self):
        for bad in (0, 4, 2.0, "2", True):
            self.set_both("traffic_level", bad)
            self.assert_invalid("traffic_level")

    def test_non_positive_distance(self):
        for bad in (0, -1.0, float("inf"), "3"):
            self.set_both("distance_km", bad)
            self.assert_invalid("distance_km must be")

    def test_negative_cost(self):
        self.set_both("estimated_transportation_cost", -0.5)
        self.assert_invalid("estimated_transportation_cost")

    def test_zero_cost_is_allowed(self):
        self.set_both("estimated_transportation_cost", 0.0)
        validate_road_network(self.graph, self.nodes)

    def test_distance_shorter_than_straight_line(self):
        self.set_both("distance_km", 0.01)
        self.assert_invalid("straight-line")

    def test_different_values_in_two_directions(self):
        self.graph["N1"]["N2"]["distance_km"] += 1
        self.assert_invalid("not identical")

    def test_missing_reverse_edge(self):
        del self.graph["N2"]["N1"]
        self.assert_invalid("not identical")

    def test_self_loop(self):
        self.graph["N1"]["N1"] = dict(self.graph["N1"]["N2"])
        self.assert_invalid("itself")

    def test_unknown_neighbor(self):
        self.graph["N1"]["N999"] = dict(self.graph["N1"]["N2"])
        self.assert_invalid("unknown node")

    def test_node_without_graph_entry(self):
        del self.graph["N25"]
        self.assert_invalid("no entry")

    def test_empty_nodes(self):
        with self.assertRaises(ValueError):
            validate_road_network({}, {})


class GraphLoaderTests(unittest.TestCase):
    NODES = [
        {"id": "A", "name": "Point A", "latitude": -12.0, "longitude": 45.0},
        {"id": "B", "name": "Point B", "latitude": -12.01, "longitude": 45.0},
    ]
    EDGE = {"from": "A", "to": "B", "distance_km": 2,
            "traffic_level": 1, "estimated_transportation_cost": 8}

    def load(self, nodes=None, edges=None):
        data = {"nodes": self.NODES if nodes is None else nodes,
                "edges": [self.EDGE] if edges is None else edges}
        return load_road_network(write_temp(self, "roads.json", json.dumps(data)))

    def test_works_for_any_area(self):
        graph, nodes = self.load()
        self.assertEqual(set(nodes), {"A", "B"})
        self.assertIsInstance(graph["B"]["A"]["distance_km"], float)

    def test_default_path_works(self):
        graph, nodes = load_road_network()
        self.assertTrue(graph and nodes)

    def test_bad_files_raise_value_error(self):
        cases = {
            "duplicate node": {"nodes": self.NODES + [self.NODES[0]]},
            "node without id": {"nodes": [{"name": "X"}]},
            "unknown node": {"edges": [dict(self.EDGE, to="Z")]},
            "duplicate edge": {"edges": [self.EDGE, dict(self.EDGE, **{"from": "B", "to": "A"})]},
            "edge without end": {"edges": [{"from": "A"}]},
            "missing field": {"edges": [{"from": "A", "to": "B"}]},
            "self loop": {"edges": [dict(self.EDGE, to="A")]},
        }
        for label, arguments in cases.items():
            with self.subTest(label), self.assertRaises(ValueError):
                self.load(**arguments)

    def test_broken_json(self):
        with self.assertRaises(ValueError):
            load_road_network(write_temp(self, "roads.json", "{not json"))

    def test_wrong_top_level(self):
        with self.assertRaises(ValueError):
            load_road_network(write_temp(self, "roads.json", "[]"))


# ------------------------------------------------------------ hospital database

class HospitalDataTests(DataTestCase):
    def test_count_and_unique_ids(self):
        self.assertTrue(12 <= len(self.hospitals) <= 15)
        ids = [h["hospital_id"] for h in self.hospitals]
        self.assertEqual(len(ids), len(set(ids)))

    def test_schema(self):
        for hospital in self.hospitals:
            self.assertEqual(set(hospital), set(HOSPITAL_FIELDS))
            self.assertIsInstance(hospital["latitude"], float)
            self.assertIsInstance(hospital["longitude"], float)
            self.assertIsInstance(hospital["is_available"], bool)
            self.assertTrue(hospital["specialties"])

    def test_node_ids_exist(self):
        for hospital in self.hospitals:
            self.assertIn(hospital["node_id"], self.nodes)

    def test_hospital_is_close_to_its_node(self):
        for hospital in self.hospitals:
            distance = haversine_km(
                hospital["latitude"], hospital["longitude"],
                *get_node_coordinates(self.nodes, hospital["node_id"]))
            self.assertLess(distance, 0.3, hospital["hospital_id"])

    def test_specialties_use_shared_vocabulary(self):
        self.assertLessEqual(set(get_supported_specialties(self.hospitals)), VOCABULARY)


class HospitalFilterTests(DataTestCase):
    def test_only_available_by_default(self):
        result = filter_hospitals(self.hospitals, "cardiology")
        self.assertTrue(result)
        self.assertTrue(all(h["is_available"] for h in result))

    def test_can_include_unavailable(self):
        self.assertGreater(
            len(filter_hospitals(self.hospitals, "cardiology", only_available=False)),
            len(filter_hospitals(self.hospitals, "cardiology")))

    def test_case_and_whitespace_are_ignored(self):
        expected = filter_hospitals(self.hospitals, "internal_medicine")
        for text in ("Internal_Medicine", "  internal medicine  ", "INTERNAL   MEDICINE"):
            self.assertEqual(filter_hospitals(self.hospitals, text), expected, text)

    def test_no_match_or_bad_input_returns_empty_list(self):
        for text in ("psychiatry", "", "   ", None, 5):
            self.assertEqual(filter_hospitals(self.hospitals, text), [])

    def test_supported_specialties_sorted_and_unique(self):
        result = get_supported_specialties(self.hospitals)
        self.assertEqual(result, sorted(set(result)))

    def test_get_hospital_by_id(self):
        self.assertEqual(get_hospital_by_id(self.hospitals, "H1")["hospital_id"], "H1")
        self.assertIsNone(get_hospital_by_id(self.hospitals, "H999"))


class HospitalValidationTests(DataTestCase):
    def assert_invalid(self, message):
        with self.assertRaisesRegex(ValueError, message):
            validate_hospitals(self.hospitals, self.nodes)

    def test_duplicate_id(self):
        self.hospitals.append(copy.deepcopy(self.hospitals[0]))
        self.assert_invalid("Duplicate")

    def test_missing_field(self):
        del self.hospitals[0]["name"]
        self.assert_invalid("missing field")

    def test_empty_name(self):
        self.hospitals[0]["name"] = "  "
        self.assert_invalid("name")

    def test_bad_coordinates(self):
        for bad in (181.0, "31", float("nan")):
            self.hospitals[0]["longitude"] = bad
            self.assert_invalid("longitude")

    def test_empty_specialties(self):
        self.hospitals[0]["specialties"] = []
        self.assert_invalid("specialties")

    def test_availability_must_be_bool(self):
        self.hospitals[0]["is_available"] = "true"
        self.assert_invalid("is_available")

    def test_unknown_node_only_checked_when_ids_given(self):
        self.hospitals[0]["node_id"] = "N999"
        validate_hospitals(self.hospitals)
        self.assert_invalid("unknown node_id")

    def test_empty_list(self):
        with self.assertRaises(ValueError):
            validate_hospitals([])


class HospitalLoaderTests(unittest.TestCase):
    HEADER = ",".join(HOSPITAL_FIELDS) + "\n"

    def load(self, text):
        return load_hospitals(write_temp(self, "hospitals.csv", text))

    def test_parsing(self):
        hospital = self.load(
            self.HEADER + "H1, Test ,1.5,2.5, Cardiology | Internal Medicine||cardiology,TRUE,A\n")[0]
        self.assertEqual(hospital["name"], "Test")
        self.assertEqual(hospital["specialties"], ["cardiology", "internal_medicine"])
        self.assertIs(hospital["is_available"], True)

    def test_excel_byte_order_mark(self):
        hospitals = self.load("﻿" + self.HEADER + "H1,A,1,2,ent,false,N1\n")
        self.assertIs(hospitals[0]["is_available"], False)

    def test_default_path_works(self):
        self.assertTrue(load_hospitals())

    def test_bad_files_raise_value_error(self):
        rows = {
            "bad latitude": "H1,A,north,2,ent,true,N1",
            "bad availability": "H1,A,1,2,ent,yes,N1",
            "no specialties": "H1,A,1,2,,true,N1",
            "short row": "H1,A,1,2",
            "extra value": "H1,A,1,2,ent,true,N1,extra",
            "duplicate id": "H1,A,1,2,ent,true,N1\nH1,B,1,2,ent,true,N1",
            "header only": "",
        }
        for label, row in rows.items():
            with self.subTest(label), self.assertRaises(ValueError):
                self.load(self.HEADER + row + "\n")

    def test_missing_column(self):
        with self.assertRaisesRegex(ValueError, "missing column"):
            self.load("hospital_id,name\nH1,A\n")


# --------------------------------------------- demo scenarios (sample data only)

class DemoScenarioTests(DataTestCase):
    """The built-in cases. They check the input data, never a recommendation."""

    START = "N1"

    def isolated_nodes(self):
        return [node_id for node_id, neighbors in self.graph.items() if not neighbors]

    def test_1_core_case_nearby_is_congested_farther_is_smoother_and_cheaper(self):
        offering = filter_hospitals(self.hospitals, "cardiology", only_available=False)
        self.assertIn(len(offering), (3, 4))
        available = {h["hospital_id"] for h in filter_hospitals(self.hospitals, "cardiology")}
        self.assertTrue({"H2", "H5"} <= available)

        near = get_hospital_by_id(self.hospitals, "H2")["node_id"]
        far = get_hospital_by_id(self.hospitals, "H5")["node_id"]

        # Every road into the nearby hospital is heavily congested.
        self.assertTrue(all(e["traffic_level"] == 3 for e in self.graph[near].values()))

        # There is a fully quiet route to the farther hospital.
        route = [self.START, "N5", far]
        roads = [get_edge(self.graph, a, b) for a, b in zip(route, route[1:])]
        self.assertTrue(all(road["traffic_level"] == 1 for road in roads))

        # Farther: even the straight line to it is longer than the road to the near one.
        straight_to_far = haversine_km(*get_node_coordinates(self.nodes, self.START),
                                       *get_node_coordinates(self.nodes, far))
        self.assertGreater(straight_to_far,
                           get_edge(self.graph, self.START, near)["distance_km"])

        # Cheaper: the whole quiet route costs less than any single road into the near one.
        self.assertLess(
            sum(road["estimated_transportation_cost"] for road in roads),
            min(e["estimated_transportation_cost"] for e in self.graph[near].values()))

    def test_2_single_hospital_specialty(self):
        offering = filter_hospitals(self.hospitals, "oncology", only_available=False)
        self.assertEqual(len(offering), 1)
        self.assertTrue(offering[0]["is_available"])
        self.assertIn(offering[0]["node_id"], reachable_from(self.graph, self.START))

    def test_3_unavailable_only_specialty(self):
        offering = filter_hospitals(self.hospitals, "urology", only_available=False)
        self.assertIn(len(offering), (1, 2))
        self.assertIn("urology", get_supported_specialties(self.hospitals))
        self.assertEqual(filter_hospitals(self.hospitals, "urology"), [])

    def test_4_one_isolated_node_with_one_hospital(self):
        isolated = self.isolated_nodes()
        self.assertEqual(len(isolated), 1)
        linked = [h for h in self.hospitals if h["node_id"] == isolated[0]]
        self.assertEqual(len(linked), 1)
        self.assertTrue(linked[0]["is_available"])

    def test_4_all_other_nodes_are_connected(self):
        others = set(self.nodes) - set(self.isolated_nodes())
        self.assertEqual(reachable_from(self.graph, self.START), others)

    def test_4_a_specialty_has_reachable_and_unreachable_hospitals(self):
        connected = reachable_from(self.graph, self.START)
        flags = {h["node_id"] in connected
                 for h in filter_hospitals(self.hospitals, "dermatology")}
        self.assertEqual(flags, {True, False})

    def test_5_alternative_routes_exist(self):
        """Closing any single road still leaves the connected area fully connected."""
        connected = reachable_from(self.graph, self.START)
        for start in connected:
            for end in list(self.graph[start]):
                graph = copy.deepcopy(self.graph)
                del graph[start][end]
                del graph[end][start]
                self.assertEqual(reachable_from(graph, self.START), connected,
                                 f"{start}-{end} is the only way through")

    def test_equal_cost_case_two_hospitals_share_a_node(self):
        first = get_hospital_by_id(self.hospitals, "H7")
        second = get_hospital_by_id(self.hospitals, "H8")
        self.assertEqual(first["node_id"], second["node_id"])
        self.assertIn("pediatrics", first["specialties"])
        self.assertIn("pediatrics", second["specialties"])


if __name__ == "__main__":
    unittest.main()
