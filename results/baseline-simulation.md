# Baseline simulation results

> **Synthetic telemetry simulation.** No database was connected and no language model was evaluated.

- Seed: `20261223`
- Records: 400 (320 dev / 80 holdout)

## Overall

| Detector | False alarm rate (95% CI) | Detection rate (95% CI) | Small-allocation false alarms | Abstention | Precision | F1 |
|---|---:|---:|---:|---:|---:|---:|
| `fixed_threshold` | 37.7% [31.6%, 44.2%] | 40.8% [33.1%, 47.9%] | 73.2% | 0.0% | 44.2% | 42.5% |
| `historical_baseline` | 63.2% [57.1%, 69.3%] | 76.3% [69.8%, 82.2%] | 98.8% | 0.0% | 46.9% | 58.1% |
| `naive_resource_normalized` | 47.6% [40.7%, 53.7%] | 96.4% [93.5%, 98.8%] | 35.4% | 0.0% | 59.7% | 73.8% |
| `counterfactual_reference` | 6.9% [3.9%, 10.4%] | 76.3% [69.8%, 82.8%] | 8.5% | 9.2% | 89.0% | 82.2% |

## Holdout split

| Detector | False alarm rate | Detection rate | Abstention |
|---|---:|---:|---:|
| `fixed_threshold` | 28.6% | 38.7% | 0.0% |
| `historical_baseline` | 57.1% | 80.6% | 0.0% |
| `naive_resource_normalized` | 53.1% | 93.5% | 0.0% |
| `counterfactual_reference` | 8.2% | 77.4% | 7.5% |

## Scenario counts

- `benign_concurrency_queueing`: 50
- `benign_data_growth`: 50
- `benign_small_allocation`: 51
- `control`: 80
- `fault_failed_partition_pruning`: 51
- `fault_skew_spill`: 47
- `fault_worse_plan`: 71

## Limitations

- Synthetic telemetry only; no ClickHouse, MySQL, StarRocks, Kyuubi, or Vertica system was connected.
- The generator and counterfactual detector share modeling assumptions, so detector ranking validates the harness rather than proving real-world efficacy.
- No language model, including GPT-Ada, was evaluated.
- The planned database pilot uses 25-40 injected fault cases plus matched controls; its confidence intervals will be wider than this 400-record harness validation.
