"""End-to-end tests for the integration layer (filter -> ML -> A* -> routes)."""

import math
import unittest
from datetime import datetime

from integration.analysis import compare_algorithms
from integration.pipeline import load_resources, run_pipeline

WEEKDAY = datetime(2026, 12, 15, 9, 0)   # Tuesday
WEEKEND = datetime(2026, 12, 19, 9, 0)   # Saturday


class TestPipeline(unittest.TestCase):

    def test_specialty_in_multiple_hospitals(self):
        result = run_pipeline("cardiology", "N1", WEEKDAY)
        self.assertEqual(result["status"], "success")
        self.assertGreater(len(result["results"]), 1)
        times = [r["travel_time_min"] for r in result["results"]]
        self.assertEqual(times, sorted(times))
        self.assertEqual([r["rank"] for r in result["results"]], [1, 2, 3])

    def test_unavailable_hospitals_are_excluded_and_reported(self):
        result = run_pipeline("cardiology", "N1", WEEKDAY)
        names = {r["hospital_name"] for r in result["results"]}
        self.assertNotIn("Medical District Specialist Hospital", names)
        self.assertEqual(len(result["excluded"]), 1)

    def test_specialty_only_in_one_hospital(self):
        result = run_pipeline("oncology", "N20", WEEKDAY)
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["results"]), 1)

    def test_all_hospitals_recorded_unavailable(self):
        result = run_pipeline("urology", "N1", WEEKDAY)
        self.assertEqual(result["status"], "no_hospitals")
        self.assertEqual(len(result["excluded"]), 2)

    def test_unreachable_hospital(self):
        result = run_pipeline("oncology", "N25", WEEKDAY)   # N25 has no roads
        self.assertEqual(result["status"], "no_route")
        self.assertEqual(len(result["unreachable"]), 1)

    def test_start_node_is_the_hospital_node(self):
        result = run_pipeline("internal_medicine", "N5", WEEKDAY)
        best = result["results"][0]
        self.assertEqual(best["node_id"], "N5")
        self.assertEqual(best["travel_time_min"], 0.0)
        self.assertTrue(best["already_there"])

    def test_invalid_inputs(self):
        self.assertEqual(run_pipeline("magic", "N1", WEEKDAY)["status"], "error")
        self.assertEqual(run_pipeline("cardiology", "N999", WEEKDAY)["status"], "error")
        self.assertEqual(run_pipeline("cardiology", "N1", "tomorrow")["status"], "error")

    def test_route_totals_match_the_legs(self):
        for route in run_pipeline("cardiology", "N1", WEEKDAY)["results"]:
            self.assertAlmostEqual(
                route["travel_time_min"], sum(l["Predicted time (min)"] for l in route["legs"]), delta=0.2)
            self.assertAlmostEqual(
                route["transport_cost"], sum(l["Est. cost (EGP)"] for l in route["legs"]), delta=0.2)

    def test_departure_time_changes_predictions(self):
        weekday = run_pipeline("cardiology", "N1", WEEKDAY)["results"][0]["travel_time_min"]
        weekend = run_pipeline("cardiology", "N1", WEEKEND)["results"][0]["travel_time_min"]
        self.assertNotEqual(weekday, weekend)


class TestAStarAgainstDijkstra(unittest.TestCase):

    def test_same_optimal_cost_for_every_start_and_specialty(self):
        resources = load_resources()
        for specialty in resources["specialties"]:
            for start in resources["nodes"]:
                for row in compare_algorithms(specialty, start, WEEKDAY):
                    self.assertTrue(row["same_cost"], (specialty, start, row))
                    if row["reachable"]:
                        self.assertTrue(math.isfinite(row["astar_cost"]))


if __name__ == "__main__":
    unittest.main()
