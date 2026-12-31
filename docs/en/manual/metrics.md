# Read and save run metrics

In [experiment 05](../lab-notebook/05-ensemble-fanout.md), the six selected answers cost $0.132801
and all 20 candidates together cost $0.496812. Both totals are projections from synthetic data and
example rates, so there is no Azure charge behind them. The steps below save that run to a history
file and show which fields hold the two totals and the difference between them.

## Save one run and read it back

Run both commands from the repository root. The first runs the offline `ensemble` experiment and
adds a summary to a local history file. The second reads the latest summary back. Neither one
contacts Azure.

```bash
cost-router metrics emit ensemble --store results/local/metrics.jsonl
cost-router metrics history --store results/local/metrics.jsonl \
  --experiment ensemble --limit 1 --json
```

The first command prints 15 data points. The second prints a list with one summary in it. These are
some of its fields:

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

## How the totals add up

One of the six tasks is the `parse_duration` patch (`t-0003`). In its saved checks `swift-coder`
fails the tests, and `balanced-pro`, `deep-reasoner` and `premium-max` pass. When candidates tie, the
policy order decides, and `balanced-pro` comes first of the three. All four names are placeholders.
The program reads the checks from a file (`source: fixture`) and never asks a model for code.

| What you get | Field | How it is counted |
| --- | --- | --- |
| Share of tasks passed | `coverage` | `accepted / tasks` = 6/6. This is the offline task pass rate, which is different from grading coverage. |
| Cost of the selected answers | `routed_usd` | One selected answer per task. `delta_pct = 0.4703` means this is 47.03% below the premium baseline, the $0.250728 it would cost to use the most expensive candidate every time. |
| Cost of every candidate | `fanout_usd` | All attempts on tasks in `compare` mode, including answers that weren't selected. At $0.496812 it is higher than the premium baseline. |
| Cost of the answers that weren't selected | `ensemble_tax_usd` | All candidates minus the selected ones on the same tasks: $0.496812 − $0.132801 = $0.364011. |
| Full cost relative to the selected cost | `tax_ratio` | All candidates divided by the selected ones on the same tasks: 3.74×. |

`fanout_usd` already includes the selected answers, so adding `routed_usd` to it counts them twice.
If a run mixes tasks checked in order with tasks where every candidate is compared, add only
`ensemble_tax_usd` to `routed_usd`. That brings in the candidates that were compared and not
selected, but it leaves out the failed attempts on tasks checked in order.

??? note "The same numbers in Python"
    `fanout_stats` reads `mode`, `attempts` and `chosen` from each trace. The `winner_usd` it returns
    covers only `compare` tasks, while `routed_usd` in the history covers every task. If a run has no
    `compare` tasks, `winner_usd` and `tax_ratio` are both zero.

    ```python
    from router.experiment import load_experiment, run_experiment
    from router.metrics import extract_experiment_metrics, fanout_stats

    result = run_experiment(load_experiment("ensemble"))
    stats = fanout_stats(result.report.traces)
    print(stats["winner_usd"], stats["fanout_usd"])  # 0.132801 0.496812
    metrics = extract_experiment_metrics(result)
    print(metrics.run_id, metrics.recorded_at)  # 38fb40ba53080601 None
    ```

## Check the source before comparing rows

You can also add to the history by passing `--metrics-store results/local/metrics.jsonl` to
`cost-router experiment run ensemble` or `cost-router hero`. Each recording gets a UTC time in
`recorded_at`. Two runs with the same headline results can share a `run_id`, so use the time to tell
them apart. A matching `run_id` also says nothing about how each model was selected.

Use `--json` to see `source`, `measured` and `dimensions` for each row. The
[older adapter](foundry-live.md), for example, can write `foundry-live` rows to the same file. A row
based on a recorded response isn't a new live run. When its answers were never graded, the history
can show `cov=0.0%`, which doesn't mean that every answer failed. The router cost in these rows
leaves out the router's markup for input tokens, so you can't use it to claim a saving.

??? note "Use the same format in a service or exporter"
    `JsonlMetricsStore.history()` returns the oldest row first, and `latest_per_experiment()` returns
    the last row for each experiment name. To save the runs you request from a local service, pass
    `metrics_store=JsonlMetricsStore("results/local/metrics.jsonl")` to `RouterService`.
    `GET /experiment?name=ensemble` then runs the experiment offline and records it.
    `GET /experiments` lists the projections without recording anything.

    `ExperimentMetrics.to_metric_records()` turns a run into Azure Monitor or OpenTelemetry data
    points with `name`, `value`, `unit`, `timestamp` and `dimensions`. For this run,
    `router.ensemble.tax_usd` is `0.364011` USD. `record_experiment_metrics()` can write the history
    row and pass the points to `FoundryMetricsEmitter`.

    `metrics emit` only captures the points locally. It says "configured" if you set
    `--connection-string`, `AZURE_AI_FOUNDRY_CONNECTION_STRING` or
    `APPLICATIONINSIGHTS_CONNECTION_STRING`, but it doesn't send anything. A custom `sink` can send
    records outside the process. Before you enable a paid export, remove identifiers, keep secrets
    out of commands and dimensions, and get explicit approval.

## Building it with the Foundry API {#foundry-api}

The `ensemble` summary above was calculated without calling a model. To get the same kind of figures
from real calls, you have to grade each reply, work out its cost and add up the results. The samples
below do that for one task. They all work out the cost with `cost_of` from
[`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py).

| Field in the history | Sample | Where to look in its output |
| --- | --- | --- |
| `routed_usd`, `fanout_usd`, `ensemble_tax_usd` | [`call_in_parallel.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py) | In the same order: `kept`, `all 3 calls` and the difference between the two |
| `baseline_usd` | [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py) | `all calls` in the `premium only` row |
| `coverage` | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) | `tasks passed` |

The first sample calls every candidate, as in experiment 05. A stand-in server on your own machine
answers unless you add `--live`.

```bash
# Free, on the stand-in server (its costs come from made-up token counts)
python samples/foundry/call_in_parallel.py

# Makes 3 calls to your Azure deployments (billed)
python samples/foundry/call_in_parallel.py --live
```

The samples only print their results and don't add a row to the history. To keep a record of real
calls, use [`record_calls.py`](ledger.md#foundry-api), which saves one row per call. The pages for
experiments [05](../lab-notebook/05-ensemble-fanout.md#foundry-api),
[08](../lab-notebook/08-arena.md#foundry-api) and
[12](../lab-notebook/12-router-modes-measured.md#foundry-api) explain the code and output of the
samples in the table, and [Foundry API sample code](foundry-samples.md) shows how to install them.

The history holds only totals. To check how a particular model was selected,
[replay the audit ledger](ledger.md).
