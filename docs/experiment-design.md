# Experiment design

## Research question

When query resources vary, can a diagnostic agent distinguish an actionable
execution regression from benign explanations—small allocation, legitimate
data growth, concurrency, and queueing—better than fixed thresholds,
historical baselines, and naive resource normalization, while releasing no
recommendation that lacks cited evidence?

"Slow" is defined counterfactually: the elapsed time of the same query, data,
and concurrency at a stated reference allocation, or without the suspected
fault. Allocation is treated as a confounder as well as a scaling factor,
because heavier queries may receive larger allocations.

## Hypotheses

- **H1 (false alarms):** A counterfactual-reference detector will have a
  lower false-alarm rate than fixed-threshold, historical-baseline, and naive
  resource-normalized detectors, especially on small-allocation controls.
- **H2 (detection trade-off):** The reduction in false alarms will cost some
  detection rate relative to the most aggressive baseline; the size of that
  trade-off, not a single accuracy number, is the result to report.
- **H3 (evidence gate):** Requiring cited supporting counters and abstaining
  on incomplete profiles will keep unsupported recommendations released at
  zero, at a measurable abstention cost.
- **H4 (model necessity, future):** A frontier multi-agent model will beat a
  current public strong model under the *same* tools, evidence format, and
  case set. If it does not, the correct conclusion is that the stronger model
  was not necessary for this problem.

## Current stage: synthetic telemetry simulation

The repository currently generates labeled synthetic execution records only.
No database is connected. The baseline report uses 400 records (seed
20261223, 320 dev / 80 holdout) to validate the harness, metrics, and
confidence-interval code. Because the generator and detector share modeling
assumptions, these numbers must not be quoted as database or model results.

## Planned database pilot

- **Engines:** local ClickHouse plus MySQL or StarRocks in containers.
- **Data:** generated tables and query patterns only. No production data, no
  employer code, accounts, or infrastructure.
- **Variable resources:** container CPU/memory caps at several levels,
  explicitly labeled as a simulation of variable quotas, not as Kyuubi.
- **Cases:** 25–40 injected fault cases plus matched benign controls.
  Fault classes: failed partition pruning, data skew/spill, worse plan or
  missing projection/index, and resource misconfiguration. Benign controls:
  small allocation, legitimate data growth, concurrency, and queueing.
- **Holdout:** at least 20% of cases are held out from detector development
  and prompt/tool iteration. Ground truth is recorded before any system sees
  the case.
- **Extension conditions:** Kyuubi or Vertica access, shadow mode, and real
  workloads require system accounts and written authorization first. They are
  not part of the pilot promise.

## Comparison arms

1. Rule-based detectors (fixed threshold, historical baseline, naive
   normalization, counterfactual reference).
2. A current public strong model with the same tools, evidence format, and
   abstention rules.
3. A frontier multi-agent model (for example GPT-Ada) **only if** access is
   granted through a legitimate program.
4. The same frontier setup without the challenger agent (ablation), because
   same-family self-checking can share blind spots.

Arm 3 minus arm 2 estimates the stronger model's increment. Arm 3 minus
arm 4 estimates the challenger's increment. Neither increment is assumed.

## Metrics

Primary metrics, always with sample sizes and bootstrap 95% confidence
intervals:

- false-alarm rate on non-fault cases, with the small-allocation subset
  reported separately;
- detection rate on injected faults (abstentions count as not detected).

Secondary metrics: root-cause accuracy, abstention rate, precision, F1,
human review minutes per case, and cost per case where a model API is used.

Hard gate: **unsupported recommendations released = 0.** Any breach is
reported case by case. No absolute accuracy target is set in advance; success
is a relative improvement over the same-scaffold baselines with intervals
shown, including when the interval includes zero.

With only 25–40 fault cases, intervals will be wide. That is reported, not
smoothed over, and negative results are publishable outcomes.

## Safety and data boundaries

- SQL text, comments, identifiers, and error messages are untrusted input,
  never instructions to the agent (prompt-injection surface).
- Agent tools are read-only inside the sandbox; reruns have resource caps and
  timeouts; no production credentials exist in the pilot.
- Consequential recommendations (query rewrites, configuration, resource
  policy) require human approval. The pilot applies no change automatically.
- Incomplete evidence returns a deterministic execution profile plus
  "insufficient evidence" and a list of what is missing.
- The project is independent and one-person, based in Beijing, mainland
  China. Eligibility for any external early-access program must be confirmed
  by that program; location and structure are disclosed, not disguised.
