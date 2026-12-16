import unittest

from search.heuristics import heuristic, minimum_time_per_km
from search.search_algorithms import a_star


class TestHeuristicAndAStar(unittest.TestCase):
    def setUp(self):
        self.nodes = {
            "A": {"latitude": 30.0, "longitude": 31.0},
            "B": {"latitude": 30.0, "longitude": 31.02},
            "C": {"latitude": 30.0, "longitude": 31.04},
            "D": {"latitude": 30.0, "longitude": 31.01},
        }
        self.graph = {
            "A": {
                "B": {"distance_km": 2.0, "weight": 6.0, "predicted_time": 6.0},
                "D": {"distance_km": 1.0, "weight": 2.0, "predicted_time": 2.0},
            },
            "B": {
                "A": {"distance_km": 2.0, "weight": 6.0, "predicted_time": 6.0},
                "C": {"distance_km": 2.0, "weight": 6.0, "predicted_time": 6.0},
            },
            "C": {"B": {"distance_km": 2.0, "weight": 6.0, "predicted_time": 6.0}},
            "D": {
                "A": {"distance_km": 1.0, "weight": 2.0, "predicted_time": 2.0},
                "C": {"distance_km": 3.0, "weight": 3.0, "predicted_time": 3.0},
            },
        }

    def test_heuristic_is_nonzero_for_distinct_nodes_with_positive_costs(self):
        self.assertGreater(heuristic("A", "C", self.nodes, self.graph), 0)

    def test_minimum_minutes_per_km(self):
        self.assertAlmostEqual(minimum_time_per_km(self.graph), 1.0)

    def test_astar_returns_best_path_and_cost(self):
        path, cost = a_star(self.graph, "A", "C", self.nodes)
        self.assertEqual(path, ["A", "D", "C"])
        self.assertAlmostEqual(cost, 5.0)

    def test_start_equals_goal(self):
        self.assertEqual(a_star(self.graph, "A", "A", self.nodes), (["A"], 0.0))

    def test_unreachable_goal(self):
        disconnected_graph = {"A": {}, "C": {}}
        path, cost = a_star(disconnected_graph, "A", "C", self.nodes)
        self.assertIsNone(path)
        self.assertEqual(cost, float("inf"))


if __name__ == "__main__":
    unittest.main()
