"""Labeled synthetic query telemetry.

The generator is deliberately explicit about its assumptions. Elapsed time is
modeled from base work, resource allocation, concurrency, benign data growth,
queueing, and (for some records) an injected actionable fault. Counters are
noisy observations of those latent factors, not database measurements.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass


BENIGN_SCENARIOS = (
    "control",
    "benign_small_allocation",
    "benign_data_growth",
    "benign_concurrency_queueing",
)
FAULT_SCENARIOS = (
    "fault_failed_partition_pruning",
    "fault_skew_spill",
    "fault_worse_plan",
)
SCENARIOS = BENIGN_SCENARIOS + FAULT_SCENARIOS


@dataclass(frozen=True)
class QueryRecord:
    case_id: str
    split: str  # "dev" or "holdout"
    scenario: str
    actionable_regression: bool
    allocation: float  # relative to the reference allocation of 1.0
    base_work_ms: float  # latent work at reference allocation, before factors
    historical_median_ms: float  # observed baseline summary available to detectors
    concurrency_factor: float
    data_growth_factor: float
    queue_ms: float
    fault_factor: float
    elapsed_ms: float
    counterfactual_reference_ms: float
    evidence_complete: bool
    counters: dict[str, float]

    def to_dict(self) -> dict:
        return asdict(self)


def _clip(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _choose_allocation(rng: random.Random, base_work_ms: float, scenario: str) -> float:
    if scenario == "benign_small_allocation":
        return rng.choice((0.2, 0.25, 0.33, 0.5))
    # Heavier queries tend to receive more resources. This correlation is the
    # confound that makes naive elapsed/allocation normalization misleading.
    if base_work_ms < 500:
        choices = (0.5, 0.75, 1.0, 1.0, 1.5)
    elif base_work_ms < 1200:
        choices = (0.5, 1.0, 1.0, 1.5, 2.0)
    else:
        choices = (1.0, 1.5, 2.0, 2.0, 3.0, 4.0)
    return rng.choice(choices)


def generate_records(n: int = 400, seed: int = 20261223) -> list[QueryRecord]:
    """Generate ``n`` reproducible synthetic records.

    Roughly 45% are actionable injected faults and 55% are controls or benign
    explanations. Every fifth record is assigned to the holdout split.
    """
    if n <= 0:
        raise ValueError("n must be positive")
    rng = random.Random(seed)
    records: list[QueryRecord] = []

    for i in range(n):
        scenario = _scenario_for_index(rng, i)

        base_work_ms = _clip(rng.lognormvariate(math.log(800), 0.45), 150, 3500)
        allocation = _choose_allocation(rng, base_work_ms, scenario)

        concurrency_factor = 1.0
        data_growth_factor = 1.0
        queue_ms = rng.uniform(0, 40)
        fault_factor = 1.0

        if scenario == "benign_data_growth":
            data_growth_factor = rng.uniform(1.6, 3.2)
        elif scenario == "benign_concurrency_queueing":
            concurrency_factor = rng.uniform(1.3, 2.2)
            queue_ms = rng.uniform(250, 1100)
        elif scenario == "fault_failed_partition_pruning":
            fault_factor = rng.uniform(1.8, 3.6)
        elif scenario == "fault_skew_spill":
            fault_factor = rng.uniform(1.6, 3.0)
        elif scenario == "fault_worse_plan":
            fault_factor = rng.uniform(1.5, 2.8)

        # Mild background variation applies to every scenario.
        if scenario not in ("benign_concurrency_queueing",):
            concurrency_factor *= rng.uniform(0.95, 1.25)
        if scenario != "benign_data_growth":
            data_growth_factor *= rng.uniform(0.95, 1.15)

        noise = rng.lognormvariate(0, 0.12)
        elapsed_ms = (
            base_work_ms
            * data_growth_factor
            * concurrency_factor
            * fault_factor
            / allocation
            * noise
            + queue_ms
        )
        # Counterfactual: same query, data, and concurrency; reference
        # allocation; suspected actionable fault removed; no queueing.
        counterfactual_reference_ms = (
            base_work_ms * data_growth_factor * concurrency_factor
        )
        historical_median_ms = base_work_ms * rng.lognormvariate(0, 0.10)

        counters = _make_counters(
            rng,
            scenario=scenario,
            data_growth_factor=data_growth_factor,
            fault_factor=fault_factor,
            queue_ms=queue_ms,
            concurrency_factor=concurrency_factor,
        )
        records.append(
            QueryRecord(
                case_id=f"syn-{i + 1:04d}",
                split="holdout" if i % 5 == 4 else "dev",
                scenario=scenario,
                actionable_regression=scenario in FAULT_SCENARIOS,
                allocation=round(allocation, 4),
                base_work_ms=round(base_work_ms, 3),
                historical_median_ms=round(historical_median_ms, 3),
                concurrency_factor=round(concurrency_factor, 4),
                data_growth_factor=round(data_growth_factor, 4),
                queue_ms=round(queue_ms, 3),
                fault_factor=round(fault_factor, 4),
                elapsed_ms=round(elapsed_ms, 3),
                counterfactual_reference_ms=round(counterfactual_reference_ms, 3),
                evidence_complete=rng.random() >= 0.10,
                counters=counters,
            )
        )
    return records


def _scenario_for_index(rng: random.Random, i: int) -> str:
    # Weighted draw: 55% benign/control, 45% actionable faults.
    return rng.choices(
        SCENARIOS,
        weights=(0.18, 0.14, 0.12, 0.11, 0.15, 0.15, 0.15),
        k=1,
    )[0]


def _make_counters(
    rng: random.Random,
    *,
    scenario: str,
    data_growth_factor: float,
    fault_factor: float,
    queue_ms: float,
    concurrency_factor: float,
) -> dict[str, float]:
    # Counter distributions overlap between benign and fault scenarios on
    # purpose: a supporting counter is evidence, not a leaked label.
    rows_scanned_ratio = data_growth_factor * rng.lognormvariate(0, 0.18)
    partition_pruning_ratio = rng.uniform(0.35, 0.98)
    skew_ratio = rng.uniform(1.0, 3.4)
    spill_mb = rng.uniform(0, 180) if rng.random() < 0.08 else rng.uniform(0, 30)
    plan_cost_ratio = rng.uniform(0.85, 1.8)

    if scenario == "fault_failed_partition_pruning":
        partition_pruning_ratio = rng.uniform(0.02, 0.62)
        rows_scanned_ratio *= rng.uniform(1.3, 3.0)
    elif scenario == "fault_skew_spill":
        skew_ratio = rng.uniform(2.0, 9.0)
        spill_mb = rng.uniform(20, 1200)
    elif scenario == "fault_worse_plan":
        plan_cost_ratio = rng.uniform(1.25, 3.4)

    return {
        "rows_scanned_ratio": round(rows_scanned_ratio, 4),
        "partition_pruning_ratio": round(partition_pruning_ratio, 4),
        "skew_ratio": round(skew_ratio, 4),
        "spill_mb": round(spill_mb, 3),
        "plan_cost_ratio": round(plan_cost_ratio, 4),
        "queue_ms_observed": round(queue_ms * rng.lognormvariate(0, 0.15), 3),
        "concurrency_observed": round(
            concurrency_factor * rng.lognormvariate(0, 0.15), 4
        ),
        "fault_factor_observed_proxy": round(
            fault_factor * rng.lognormvariate(0, 0.25), 4
        ),
    }
