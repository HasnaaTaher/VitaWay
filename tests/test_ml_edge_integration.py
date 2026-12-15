import unittest
from datetime import datetime
from unittest.mock import patch

from machine_learning.edge_cost_integration import add_predicted_edge_weights


class TestMLEdgeIntegration(unittest.TestCase):
    def setUp(self):
        self.graph = {
            "N1": {"N2": {"distance_km": 2.0, "traffic_level": 2}},
            "N2": {"N1": {"distance_km": 2.0, "traffic_level": 2}},
        }
        self.departure_time = datetime(2026, 12, 14, 15, 30)  # Monday? fixed data

    @patch("machine_learning.edge_cost_integration.predict_travel_time", return_value=8.25)
    def test_adds_predicted_time_and_weight_without_mutating_input(self, mock_predict):
        result = add_predicted_edge_weights(self.graph, self.departure_time)

        self.assertEqual(result["N1"]["N2"]["predicted_time"], 8.25)
        self.assertEqual(result["N1"]["N2"]["weight"], 8.25)
        self.assertNotIn("weight", self.graph["N1"]["N2"])
        mock_predict.assert_any_call(
            distance_km=2.0,
            departure_hour=15,
            day_of_week=0,
            is_weekend=0,
            traffic_level=2,
        )
        self.assertEqual(mock_predict.call_count, 2)

    @patch("machine_learning.edge_cost_integration.predict_travel_time", return_value=8.25)
    def test_applies_predictions_to_each_direction(self, mock_predict):
        result = add_predicted_edge_weights(self.graph, self.departure_time)
        self.assertEqual(result["N1"]["N2"]["weight"], 8.25)
        self.assertEqual(result["N2"]["N1"]["weight"], 8.25)
        self.assertEqual(mock_predict.call_count, 2)

    @patch("machine_learning.edge_cost_integration.predict_travel_time", return_value=-1)
    def test_rejects_negative_prediction(self, mock_predict):
        with self.assertRaises(ValueError):
            add_predicted_edge_weights(self.graph, self.departure_time)

    def test_rejects_missing_edge_features(self):
        invalid_graph = {"N1": {"N2": {"traffic_level": 2}}}
        with self.assertRaises(ValueError):
            add_predicted_edge_weights(invalid_graph, self.departure_time)


if __name__ == "__main__":
    unittest.main()
