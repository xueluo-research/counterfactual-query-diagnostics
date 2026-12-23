import unittest
from dataclasses import replace

from counterfactual_query_diagnostics.detectors import DETECTORS, run_detector
from counterfactual_query_diagnostics.simulation import generate_records


class DetectorTests(unittest.TestCase):
    def setUp(self):
        self.records = generate_records(n=400, seed=20261223)

    def test_all_detectors_run(self):
        for name in DETECTORS:
            for record in self.records[:20]:
                decision = run_detector(name, record)
                self.assertEqual(decision.detector, name)

    def test_counterfactual_abstains_on_incomplete_evidence(self):
        record = replace(self.records[0], evidence_complete=False)
        decision = run_detector("counterfactual_reference", record)
        self.assertTrue(decision.abstained)
        self.assertFalse(decision.flagged)
        self.assertFalse(decision.recommendation_released)

    def test_unknown_detector_raises(self):
        with self.assertRaises(ValueError):
            run_detector("does_not_exist", self.records[0])


if __name__ == "__main__":
    unittest.main()
