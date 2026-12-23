"""Four slow-query / regression detectors over synthetic telemetry."""

from __future__ import annotations

from dataclasses import dataclass

from .gates import Recommendation, evaluate_gate
from .simulation import QueryRecord


@dataclass(frozen=True)
class Decision:
    detector: str
    flagged: bool
    abstained: bool
    score: float
    evidence_ids: tuple[str, ...]
    recommendation_released: bool
    reason: str


def _decision(
    detector: str,
    *,
    flagged: bool,
    score: float,
    evidence_ids: tuple[str, ...],
    required: tuple[str, ...],
    reason: str,
    abstained: bool = False,
) -> Decision:
    gate = evaluate_gate(
        Recommendation(
            claim=reason,
            evidence_ids=evidence_ids,
            required_evidence_ids=required,
        )
    )
    return Decision(
        detector=detector,
        flagged=flagged and not abstained,
        abstained=abstained,
        score=round(score, 4),
        evidence_ids=evidence_ids,
        recommendation_released=bool(flagged and not abstained and gate.released),
        reason=reason if gate.released or not flagged else gate.reason,
    )


def fixed_threshold(record: QueryRecord, threshold_ms: float = 2000.0) -> Decision:
    flagged = record.elapsed_ms > threshold_ms
    return _decision(
        "fixed_threshold",
        flagged=flagged,
        score=record.elapsed_ms / threshold_ms,
        evidence_ids=("elapsed_ms",),
        required=("elapsed_ms",),
        reason=f"elapsed {record.elapsed_ms:.0f} ms vs fixed {threshold_ms:.0f} ms",
    )


def historical_baseline(record: QueryRecord, ratio_threshold: float = 1.5) -> Decision:
    ratio = record.elapsed_ms / record.historical_median_ms
    return _decision(
        "historical_baseline",
        flagged=ratio > ratio_threshold,
        score=ratio,
        evidence_ids=("elapsed_ms", "historical_median_ms"),
        required=("elapsed_ms", "historical_median_ms"),
        reason=f"elapsed is {ratio:.2f}x the historical median",
    )


def naive_resource_normalized(
    record: QueryRecord, ratio_threshold: float = 1.5
) -> Decision:
    # The common shortcut: scale elapsed time by allocation and compare with
    # history. It ignores data growth, concurrency, queueing, and the fact
    # that allocation itself correlates with query weight.
    ratio = record.elapsed_ms * record.allocation / record.historical_median_ms
    return _decision(
        "naive_resource_normalized",
        flagged=ratio > ratio_threshold,
        score=ratio,
        evidence_ids=("elapsed_ms", "allocation", "historical_median_ms"),
        required=("elapsed_ms", "allocation", "historical_median_ms"),
        reason=f"allocation-scaled elapsed is {ratio:.2f}x the historical median",
    )


def _supporting_counter_evidence(record: QueryRecord) -> tuple[str, ...]:
    counters = record.counters
    evidence: list[str] = []
    if counters["partition_pruning_ratio"] < 0.45:
        evidence.append("partition_pruning_ratio")
    if counters["skew_ratio"] > 2.5 or counters["spill_mb"] > 100:
        evidence.append("skew_or_spill")
    if counters["plan_cost_ratio"] > 1.55:
        evidence.append("plan_cost_ratio")
    return tuple(evidence)


def counterfactual_reference(
    record: QueryRecord, ratio_threshold: float = 1.35
) -> Decision:
    """Compare elapsed time with an explicit counterfactual expectation.

    Expected elapsed time uses the historical median, allocation, observed
    rows-scanned ratio (a proxy for benign data growth), observed queueing,
    and the recorded concurrency factor. A flag additionally requires a
    supporting fault counter. Incomplete evidence abstains.
    """
    counters = record.counters
    rows_ratio = max(counters["rows_scanned_ratio"], 0.2)
    # Rows scanned also rises when pruning fails; cap the benign-growth
    # explanation so a pruning fault cannot explain itself away entirely.
    benign_rows_ratio = min(rows_ratio, 1.6) if counters["partition_pruning_ratio"] < 0.45 else rows_ratio
    expected_ms = (
        record.historical_median_ms
        * benign_rows_ratio
        * counters["concurrency_observed"]
        / record.allocation
        + counters["queue_ms_observed"]
    )
    ratio = record.elapsed_ms / expected_ms if expected_ms > 0 else 0.0
    support = _supporting_counter_evidence(record)
    evidence = (
        "elapsed_ms",
        "allocation",
        "historical_median_ms",
        "rows_scanned_ratio",
        "queue_ms_observed",
        "concurrency_factor",
    ) + support
    required = evidence if support else evidence + ("supporting_fault_counter",)

    if not record.evidence_complete:
        return _decision(
            "counterfactual_reference",
            flagged=False,
            abstained=True,
            score=ratio,
            evidence_ids=evidence,
            required=required + ("complete_execution_profile",),
            reason="insufficient evidence: execution profile is incomplete",
        )

    flagged = ratio > ratio_threshold and bool(support)
    return _decision(
        "counterfactual_reference",
        flagged=flagged,
        score=ratio,
        evidence_ids=evidence,
        required=required,
        reason=(
            f"elapsed is {ratio:.2f}x the counterfactual expectation; "
            f"supporting counters: {', '.join(support) if support else 'none'}"
        ),
    )


DETECTORS = {
    "fixed_threshold": fixed_threshold,
    "historical_baseline": historical_baseline,
    "naive_resource_normalized": naive_resource_normalized,
    "counterfactual_reference": counterfactual_reference,
}


def run_detector(name: str, record: QueryRecord) -> Decision:
    try:
        detector = DETECTORS[name]
    except KeyError as exc:
        raise ValueError(f"unknown detector: {name}") from exc
    return detector(record)
