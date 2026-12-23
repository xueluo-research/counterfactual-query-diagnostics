# Counterfactual Query Diagnostics

**Status: synthetic telemetry simulation.** This repository does not connect to
ClickHouse, MySQL, StarRocks, Kyuubi, Vertica, or any other database yet, and
it contains no measured database results and no language-model evaluation.

It is the public evidence harness for a one-person independent research
project: defining and explaining slow queries when the resources available to
each query vary, and requiring diagnostic claims to pass an evidence gate
before a recommendation is released.

## The problem

On systems where each user or workload brings a different resource allocation,
the same elapsed time can mean two very different things:

- the query plan or execution regressed; or
- the query simply received a small allocation, waited in a queue, ran under
  higher concurrency, or scanned legitimately larger data.

Fixed elapsed-time thresholds call the second case "slow" and waste
investigation time. Historical baselines help on fixed-resource engines but
are confounded by allocation, data growth, concurrency, caching, and plan
changes. Naive normalization (`elapsed * allocation`) ignores those factors
and a further confound: heavier queries tend to receive more resources, so
allocation is correlated with query weight.

## Counterfactual definition

This project frames "slow" counterfactually:

> How long would the same query, on the same data, under the same concurrency,
> have taken at a stated reference allocation, or without the suspected
> fault?

A regression claim must therefore state its reference condition, cite the
counters or plan nodes that support it, and abstain when the evidence cannot
distinguish a fault from a benign explanation.

## What is implemented now

- A seeded synthetic telemetry generator with labeled benign scenarios
  (small allocation, data growth, concurrency/queueing) and injected faults
  (failed partition pruning, skew/spill, worse plan).
- Four detectors: `fixed_threshold`, `historical_baseline`,
  `naive_resource_normalized`, and `counterfactual_reference`.
- False-alarm, detection, small-allocation false-alarm, abstention,
  precision, and F1 metrics with bootstrap 95% confidence intervals.
- An evidence gate: a recommendation with missing required evidence is not
  released; the outcome is "insufficient evidence."
- Unit tests and a reproducible baseline report in
  [`results/baseline-simulation.md`](results/baseline-simulation.md).

The generator and the counterfactual detector share modeling assumptions, so
the current ranking validates the harness and the trade-offs it can measure.
It does **not** prove real-world diagnostic efficacy.

## Run it

Python 3.11+; standard library only.

```bash
python3 -m unittest discover -s tests -v
python3 -m counterfactual_query_diagnostics --n 400 --seed 20261223 --out-dir results
```

The second command rewrites `results/baseline-simulation.json` and
`results/baseline-simulation.md`. The same seed reproduces the same records
and metrics.

## Reading the results

- **False alarm rate** is the share of non-fault records flagged as
  regressions. The small-allocation column isolates the failure mode this
  project cares about most.
- **Detection rate** is the share of injected faults flagged. Abstentions
  count as not detected; they are reported separately rather than hidden.
- Confidence intervals are bootstrap intervals over synthetic records. The
  planned database pilot is much smaller, so its intervals will be wider.

## Roadmap

1. Synthetic harness and evidence gates (this repository).
2. Local ClickHouse plus MySQL or StarRocks containers with generated data,
   container resource caps simulating variable quotas, and 25–40 injected
   fault cases plus matched controls, including a held-out set.
3. Same-scaffold comparison of rule-based diagnosis, a current public strong
   model, and—only if access is granted through a legitimate program—a
   frontier multi-agent model, with a challenger-agent ablation.
4. Kyuubi/Vertica integration only if system-account access and written
   authorization are obtained. That is an extension condition, not a promise.

See [`docs/experiment-design.md`](docs/experiment-design.md) and
[`docs/failure-taxonomy.md`](docs/failure-taxonomy.md).

## Data and affiliation boundary

This is an independent one-person research project based in Beijing, mainland
China. It is not an employer project. The repository contains no employer
code, data, accounts, credentials, customer SQL, real table names, or internal
addresses. All current data is synthetic and generated locally from a seed.
