import unittest

from counterfactual_query_diagnostics.gates import Recommendation, evaluate_gate
from counterfactual_query_diagnostics.metrics import evaluate_all, evaluate_detector
from counterfactual_query_diagnostics.simulation import generate_records


class GateTests(unittest.TestCase):
    def test_missing_evidence_blocks_release(self):
        result = evaluate_gate(
            Recommendation(
                claim="Add a projection key",
                evidence_ids=("elapsed_ms",),
                required_evidence_ids=("elapsed_ms", "plan_nodes"),
            )
        )
        self.assertFalse(result.released)
        self.assertEqual(result.missing_evidence_ids, ("plan_nodes",))

    def test_complete_evidence_releases(self):
        result = evaluate_gate(
            Recommendation(
                claim="Investigate failed partition pruning",
                evidence_ids=("elapsed_ms", "partition_pruning_ratio"),
                required_evidence_ids=("elapsed_ms", "partition_pruning_ratio"),
            )
        )
        self.assertTrue(result.released)

    def test_no_declared_evidence_blocks_release(self):
        result = evaluate_gate(
            Recommendation(claim="Trust me", evidence_ids=(), required_evidence_ids=())
        )
        self.assertFalse(result.released)


class MetricsTests(unittest.TestCase):
    def test_metrics_are_bounded_and_include_ci(self):
        records = generate_records(n=200, seed=5)
        metrics = evaluate_detector(
            "counterfactual_reference", records, bootstrap_iterations=200
        )
        for key in ("false_alarm_rate", "detection_rate", "abstention_rate"):
            self.assertGreaterEqual(metrics[key], 0)
            self.assertLessEqual(metrics[key], 1)
        self.assertIsNotNone(metrics["false_alarm_rate_ci95"])
        self.assertIsNotNone(metrics["detection_rate_ci95"])
        self.assertEqual(metrics["unsupported_recommendations_released"], 0)

    def test_evaluate_all_covers_four_detectors(self):
        results = evaluate_all(generate_records(n=100, seed=9))
        self.assertEqual(len(results), 4)


if __name__ == "__main__":
    unittest.main()
