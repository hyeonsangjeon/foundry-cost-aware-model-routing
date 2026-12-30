# Read and save run metrics

In [experiment 05](../lab-notebook/05-ensemble-fanout.md), the six answers kept
cost **$0.132801** in the simulation. Counting all 20 candidates brings the total
to **$0.496812**. Use the metrics to see what that difference buys before
comparing strategies. These are synthetic prices and outcomes, not Azure charges.

## Save one run and read it back

From the repository root, run the offline `ensemble` experiment and keep its
summary in a local history file. Neither command contacts Azure.

```bash
cost-router metrics emit ensemble --store results/local/metrics.jsonl
cost-router metrics history --store results/local/metrics.jsonl \
  --experiment ensemble --limit 1 --json
```

The first command prints 15 data points. The second returns a list with one
summary. These are selected fields from that row:

```json
{
  "accepted": 6,
  "baseline_usd": 0.250728,
  "coverage": 1.0,
  "delta_pct": 0.4703,
  "ensemble_tax_usd": 0.364011,
  "fanout_candidates": 20,
  "fanout_usd": 0.496812,
  "measured": false,
  "routed_usd": 0.132801,
  "source": "fixture",
  "tax_ratio": 3.741
}
```

## Follow one task into the totals

For the `parse_duration` patch (`t-0003`), the saved checks say `swift-coder`
failed a test. `balanced-pro`, `deep-reasoner` and `premium-max` passed.
The policy breaks the tie in favor of `balanced-pro`, the first passing
candidate in its order. All four names are placeholders. The program reads
checks from a file (`source: fixture`); it never asks these models for code.

| Question | Field | What counts |
| --- | --- | --- |
| How many tasks passed? | `coverage` | `accepted / tasks` = 6/6. This is the offline task pass rate, not grading coverage. |
| What if we count only the selected answer? | `routed_usd` | One selection per task. Against the $0.250728 premium baseline, `delta_pct = 0.4703` means 47.03% less. |
| What if we generate every candidate? | `fanout_usd` | All attempts on tasks in `compare` mode, including rejected answers. Here, $0.496812 **exceeds** the premium baseline. |
| How much went to discarded answers? | `ensemble_tax_usd` | All candidates minus the selected ones on those same tasks: $0.496812 − $0.132801 = $0.364011. |
| How much larger is the full amount? | `tax_ratio` | All candidates divided by the selected ones on those tasks: 3.74×. |

**Do not add `routed_usd` to `fanout_usd`.** That would count the selected
answers twice here. For a mix of single and multiple candidates, add only
`ensemble_tax_usd` to `routed_usd` to include the discarded candidates.

??? note "Where the numbers come from in Python"
    `fanout_stats` reads each trace's `mode`, `attempts` and `chosen` fields.
    Its `winner_usd` counts only `compare` tasks, unlike `routed_usd` in history.
    With no such tasks, `winner_usd` and `tax_ratio` are both zero.

    ```python
    from router.experiment import load_experiment, run_experiment
    from router.metrics import extract_experiment_metrics, fanout_stats

    result = run_experiment(load_experiment("ensemble"))
    stats = fanout_stats(result.report.traces)
    print(stats["winner_usd"], stats["fanout_usd"])  # 0.132801 0.496812
    metrics = extract_experiment_metrics(result)
    print(metrics.run_id, metrics.recorded_at)  # 38fb40ba53080601 None
    ```

## Compare history without mixing sources

You can also add `--metrics-store results/local/metrics.jsonl` to
`cost-router experiment run ensemble` or `cost-router hero`. Each recording
adds a UTC `recorded_at`. Identical headline results can share a `run_id`;
it is not a unique timestamp or a verification of the underlying decisions.

Use `--json` to check `source`, `measured` and `dimensions`. For example, the
[older adapter](foundry-live.md) can also write a `foundry-live` row. A recorded
response is **not a new live run**. Its ungraded result can appear as `cov=0.0%`
in history. That does not mean every answer failed. Its router cost omits
an input charge and cannot support a savings claim.

??? note "Use the same format in a service or exporter"
    `JsonlMetricsStore.history()` reads oldest first. `latest_per_experiment()`
    returns the last row for each name. To persist new requests from a local
    service, pass `metrics_store=JsonlMetricsStore("results/local/metrics.jsonl")`
    to `RouterService`. `GET /experiment?name=ensemble` records an offline run;
    `GET /experiments` lists projections without recording a new run.

    `ExperimentMetrics.to_metric_records()` produces Azure Monitor or
    OpenTelemetry data points with `name`, `value`, `unit`, `timestamp` and
    `dimensions`. For example, `router.ensemble.tax_usd` is `0.364011` USD.
    `record_experiment_metrics()` can write the row and pass the points to
    `FoundryMetricsEmitter`.

    `metrics emit` only captures locally, even if `--connection-string`,
    `AZURE_AI_FOUNDRY_CONNECTION_STRING` or `APPLICATIONINSIGHTS_CONNECTION_STRING`
    makes it say “configured”. A custom `sink` can send records outside the
    process. Keep secrets out of commands and dimensions, remove identifiers
    and get explicit approval before enabling a paid export.

Need to check a particular selection rather than its totals? [Replay the audit ledger](ledger.md).
