"""Evidence gates for diagnostic recommendations.

A recommendation may be released only when every required piece of evidence is
present and cited. Missing evidence produces an abstention, not a speculative
recommendation.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Recommendation:
    claim: str
    evidence_ids: tuple[str, ...]
    required_evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class GateResult:
    released: bool
    missing_evidence_ids: tuple[str, ...]
    reason: str


def evaluate_gate(recommendation: Recommendation) -> GateResult:
    present = set(recommendation.evidence_ids)
    missing = tuple(
        item for item in recommendation.required_evidence_ids if item not in present
    )
    if missing:
        return GateResult(
            released=False,
            missing_evidence_ids=missing,
            reason="insufficient evidence: " + ", ".join(missing),
        )
    if not recommendation.required_evidence_ids:
        return GateResult(
            released=False,
            missing_evidence_ids=(),
            reason="insufficient evidence: no required evidence was declared",
        )
    return GateResult(released=True, missing_evidence_ids=(), reason="evidence complete")
