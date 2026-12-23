"""Run the synthetic baseline simulation and write JSON + Markdown results."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from .metrics import evaluate_all
from .simulation import generate_records


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _ci(value) -> str:
    if not value:
        return "n/a"
    return f"[{value[0] * 100:.1f}%, {value[1] * 100:.1f}%]"


def build_report(n: int, seed: int) -> dict:
    records = generate_records(n=n, seed=seed)
    holdout = [r for r in records if r.split == "holdout"]
    return {
        "kind": "synthetic_telemetry_simulation",
        "database_connected": False,
        "model_evaluated": False,
        "seed": seed,
        "n": n,
        "scenario_counts": dict(sorted(Counter(r.scenario for r in records).items())),
        "split_counts": dict(sorted(Counter(r.split for r in records).items())),
        "overall": evaluate_all(records, seed=seed),
        "holdout": evaluate_all(holdout, seed=seed + 100),
        "limitations": [
            "Synthetic telemetry only; no ClickHouse, MySQL, StarRocks, Kyuubi, or Vertica system was connected.",
            "The generator and counterfactual detector share modeling assumptions, so detector ranking validates the harness rather than proving real-world efficacy.",
            "No language model, including GPT-Ada, was evaluated.",
            "The planned database pilot uses 25-40 injected fault cases plus matched controls; its confidence intervals will be wider than this 400-record harness validation.",
        ],
    }


def render_markdown(report: dict) -> str:
    lines = [
        "# Baseline simulation results",
        "",
        "> **Synthetic telemetry simulation.** No database was connected and no language model was evaluated.",
        "",
        f"- Seed: `{report['seed']}`",
        f"- Records: {report['n']} ({report['split_counts'].get('dev', 0)} dev / {report['split_counts'].get('holdout', 0)} holdout)",
        "",
        "## Overall",
        "",
        "| Detector | False alarm rate (95% CI) | Detection rate (95% CI) | Small-allocation false alarms | Abstention | Precision | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, m in report["overall"].items():
        lines.append(
            f"| `{name}` | {_pct(m['false_alarm_rate'])} {_ci(m['false_alarm_rate_ci95'])} "
            f"| {_pct(m['detection_rate'])} {_ci(m['detection_rate_ci95'])} "
            f"| {_pct(m['small_allocation_false_alarm_rate'])} "
            f"| {_pct(m['abstention_rate'])} | {_pct(m['precision'])} | {_pct(m['f1'])} |"
        )
    lines += [
        "",
        "## Holdout split",
        "",
        "| Detector | False alarm rate | Detection rate | Abstention |",
        "|---|---:|---:|---:|",
    ]
    for name, m in report["holdout"].items():
        lines.append(
            f"| `{name}` | {_pct(m['false_alarm_rate'])} | {_pct(m['detection_rate'])} | {_pct(m['abstention_rate'])} |"
        )
    lines += ["", "## Scenario counts", ""]
    for scenario, count in report["scenario_counts"].items():
        lines.append(f"- `{scenario}`: {count}")
    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in report["limitations"]]
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=400)
    parser.add_argument("--seed", type=int, default=20261223)
    parser.add_argument("--out-dir", type=Path, default=Path("results"))
    args = parser.parse_args()

    report = build_report(n=args.n, seed=args.seed)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "baseline-simulation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (args.out_dir / "baseline-simulation.md").write_text(
        render_markdown(report), encoding="utf-8"
    )
    print(f"Wrote {args.out_dir / 'baseline-simulation.json'}")
    print(f"Wrote {args.out_dir / 'baseline-simulation.md'}")


if __name__ == "__main__":
    main()
