"""Detector metrics with bootstrap confidence intervals."""

from __future__ import annotations

import random
import statistics
from collections.abc import Callable, Iterable

from .detectors import Decision, run_detector
from .simulation import QueryRecord


def _rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _bootstrap_ci(
    values: list[int], *, seed: int, iterations: int = 2000
) -> tuple[float, float] | None:
    if not values:
        return None
    rng = random.Random(seed)
    estimates = []
    n = len(values)
    for _ in range(iterations):
        estimates.append(sum(values[rng.randrange(n)] for _ in range(n)) / n)
    estimates.sort()
    return (
        estimates[int(0.025 * (iterations - 1))],
        estimates[int(0.975 * (iterations - 1))],
    )


def evaluate_detector(
    name: str,
    records: Iterable[QueryRecord],
    *,
    seed: int = 20261223,
    bootstrap_iterations: int = 2000,
) -> dict:
    rows = [(record, run_detector(name, record)) for record in records]
    faults = [(r, d) for r, d in rows if r.actionable_regression]
    non_faults = [(r, d) for r, d in rows if not r.actionable_regression]
    small_alloc_non_faults = [
        (r, d) for r, d in non_faults if r.allocation <= 0.5
    ]

    tp = sum(d.flagged for _, d in faults)
    fp = sum(d.flagged for _, d in non_faults)
    fn = len(faults) - tp
    tn = len(non_faults) - fp
    abstentions = sum(d.abstained for _, d in rows)
    unsupported_released = sum(
        1 for _, d in rows if d.recommendation_released and not d.evidence_ids
    )

    false_alarm_values = [int(d.flagged) for _, d in non_faults]
    detection_values = [int(d.flagged) for _, d in faults]
    precision = _rate(tp, tp + fp)
    recall = _rate(tp, len(faults))
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )

    return {
        "detector": name,
        "n": len(rows),
        "fault_n": len(faults),
        "non_fault_n": len(non_faults),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "false_alarm_rate": _rate(fp, len(non_faults)),
        "false_alarm_rate_ci95": _bootstrap_ci(
            false_alarm_values, seed=seed + 1, iterations=bootstrap_iterations
        ),
        "detection_rate": recall,
        "detection_rate_ci95": _bootstrap_ci(
            detection_values, seed=seed + 2, iterations=bootstrap_iterations
        ),
        "small_allocation_false_alarm_rate": _rate(
            sum(d.flagged for _, d in small_alloc_non_faults),
            len(small_alloc_non_faults),
        ),
        "small_allocation_non_fault_n": len(small_alloc_non_faults),
        "precision": precision,
        "f1": f1,
        "abstention_rate": _rate(abstentions, len(rows)),
        "unsupported_recommendations_released": unsupported_released,
    }


def evaluate_all(
    records: list[QueryRecord], *, seed: int = 20261223
) -> dict[str, dict]:
    from .detectors import DETECTORS

    return {
        name: evaluate_detector(name, records, seed=seed) for name in DETECTORS
    }
