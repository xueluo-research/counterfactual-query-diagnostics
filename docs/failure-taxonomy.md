# Failure taxonomy: evidence gates for long-running agents

Long-running agents often fail not because they cannot act, but because the
check they run cannot falsify the claim they make. Each class below names the
failure, a machine-checkable gate, and the abstention behavior when the gate
cannot pass.

## 1. Partial-frame verification

**Failure:** Checking a sample that excludes the part that broke.

**Dated example (2026-12-02):** A video assembled with ffmpeg stream-copy
concat mixed a 30 fps segment with 24 fps clips. The result had 588 frames
instead of the expected 672 over 28 seconds, and the last scene was a frozen
repeat of the previous one. Middle-scene checks passed; the defect sat in the
final scene.

**Gate:** Verify invariants over the whole artifact (expected frame count and
duration) and sample boundary regions explicitly (first and last segments),
not only the middle. For query diagnosis, the analogue is checking the full
execution profile—queueing, planning, execution, and result delivery—rather
than a single elapsed-time number.

## 2. Stale-success reporting

**Failure:** Reporting success from the action taken (button clicked, job
submitted, sync triggered) instead of from fresh evidence that the state
changed.

**Dated example (2026-12-22):** A dashboard "manual sync" reported success
while rereading the previous day's review file; the displayed data never
updated. The success signal described the click, not the data.

**Gate:** Every success claim must cite a freshness proof: data timestamp,
record count delta, content hash, or tool confirmation ID. If the proof is
unchanged from before the action, the result is "no change observed," not
success. For diagnosis, a tuning claim must cite before/after measurements
under stated conditions, not the fact that a change was applied.

## 3. Wrong-property checks

**Failure:** Measuring a convenient property instead of the claimed one—for
example checking audio volume when the claim is about audio content, or
elapsed time when the claim is about a regression.

**Gate:** Each claim declares its required evidence IDs in advance. The gate
releases a recommendation only when every required ID is present and cited.
A present-but-irrelevant measurement does not satisfy the requirement.

## 4. Missing-evidence speculation

**Failure:** Filling gaps in an execution profile with plausible narrative.

**Gate:** Missing fields are recorded as missing, never inferred. The output
is "insufficient evidence" plus the list of missing items. Abstention is a
first-class outcome and is counted in evaluation, not hidden.

## 5. Confounded comparison

**Failure:** Comparing elapsed times across different allocations, data
volumes, or concurrency levels as if conditions were equal; or normalizing
by allocation while ignoring that heavier queries receive more resources.

**Gate:** Comparisons must state the reference condition (allocation, data,
concurrency) and the benign explanations that were ruled out, with the
counters used to rule them out.

## 6. Self-confirming review

**Failure:** A second agent from the same model family "verifies" the first
agent's conclusion while sharing its blind spots and evidence selection.

**Gate:** The challenger must re-derive the conclusion from raw counters,
name at least one alternative explanation, and specify a discriminating
rerun. Challenger value is measured by ablation, not assumed.

## 7. Untrusted-input instruction following

**Failure:** SQL text, comments, identifiers, log lines, or error messages
contain text that the agent treats as instructions.

**Gate:** All workload-derived text is data, never instructions. Tools are
read-only and least-privilege; consequential actions require human approval
outside the agent loop.

## Release rule

A diagnostic recommendation is released only when:

1. its required evidence IDs are all present and cited;
2. at least one supporting fault counter is cited, not elapsed time alone;
3. benign explanations (allocation, data growth, concurrency, queueing) are
   explicitly considered; and
4. the comparison states its reference condition.

Otherwise the system abstains with "insufficient evidence." The evaluation
hard gate is zero unsupported recommendations released.
