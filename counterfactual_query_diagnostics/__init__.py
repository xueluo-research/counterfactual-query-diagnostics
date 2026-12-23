"""Synthetic telemetry simulation for counterfactual slow-query diagnosis.

This package does not connect to a database. It generates labeled synthetic
query-execution records so detector logic, metrics, and evidence gates can be
tested before any real engine integration.
"""

from .simulation import QueryRecord, generate_records
from .detectors import Decision, DETECTORS, run_detector
from .gates import Recommendation, GateResult, evaluate_gate

__all__ = [
    "QueryRecord",
    "generate_records",
    "Decision",
    "DETECTORS",
    "run_detector",
    "Recommendation",
    "GateResult",
    "evaluate_gate",
]
