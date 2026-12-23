import unittest

from counterfactual_query_diagnostics.simulation import (
    FAULT_SCENARIOS,
    generate_records,
)


class SimulationTests(unittest.TestCase):
    def test_reproducible_with_fixed_seed(self):
        first = [r.to_dict() for r in generate_records(n=50, seed=7)]
        second = [r.to_dict() for r in generate_records(n=50, seed=7)]
        self.assertEqual(first, second)

    def test_labels_match_scenarios(self):
        for record in generate_records(n=200, seed=11):
            self.assertEqual(
                record.actionable_regression,
                record.scenario in FAULT_SCENARIOS,
            )

    def test_holdout_split_is_present(self):
        records = generate_records(n=100, seed=3)
        self.assertEqual(sum(r.split == "holdout" for r in records), 20)

    def test_rejects_non_positive_n(self):
        with self.assertRaises(ValueError):
            generate_records(n=0)


if __name__ == "__main__":
    unittest.main()
