# 06 Stopping at the first pass

In [experiment 05](05-ensemble-fanout.md) the router ran every candidate on six tasks and kept the
cheapest result that passed. For experiment 06 we changed one setting so that the router tries
candidates in price order and stops at the first one that passes. It made the same six selections with
13 attempts instead of 20.

We used the same sample model names, check results and rates. Everything ran offline, and no real
model was called (`measured=false`).

## Models tried and skipped on each task

The router gives each task a value based on its difficulty, size and type. When this task value reaches
`compare_min_value` and the task has at least two candidates, the router compares all of them. We raised
that threshold from 0.75 to 1.10. No task value goes above 1.00, so in experiment 06 every task went
through its candidates one at a time.

| Task (task value) | Tried in order, selection last | Not tried |
| --- | --- | --- |
| `t-0003` (0.75) | `swift-coder` → **`balanced-pro`** | `deep-reasoner`, `premium-max` |
| `t-0007` (0.85) | `swift-coder` → **`balanced-pro`** | `deep-reasoner` |
| `t-0015` (0.85) | `mini-fast` → **`balanced-pro`** | `deep-reasoner` |
| `t-0032` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0036` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0024` (1.00) | `swift-coder` → `balanced-pro` → **`deep-reasoner`** | `premium-max` |

Both rules pick the same model on every task. In a full comparison the router keeps the cheapest
candidate that passes, and in price order that is also the first one to pass. On `t-0024` it took three
attempts to get there, because the first two candidates failed.

!!! note "What the seven failed attempts cost"
    All six tasks passed, and the selected models cost $0.132801, the same as in experiment 05. That
    is 47.0% less than the $0.250728 for using the most expensive candidate every time. The extra cost
    of comparing candidates went from $0.364011 to $0, because no task had a full comparison. The $0
    doesn't include the seven attempts that failed before another model passed. They cost $0.054893,
    which brings the total for all 13 attempts to $0.187694.

??? info "How many tasks get a full comparison at each threshold"
    The table uses the four thresholds from the [demo](/foundry-cost-aware-model-routing/demo/?run=1). Its
    cost columns and ratio count only the tasks where every candidate was compared (`compare` mode).

    | Threshold | Tasks compared | Selected (`winner_usd`) | All candidates | Extra cost | All / selected |
    | ---: | ---: | ---: | ---: | ---: | ---: |
    | 0.00 | 6 | $0.132801 | $0.496812 | $0.364011 | 3.74× |
    | 0.76 | 5 | $0.100008 | $0.316968 | $0.216960 | 3.17× |
    | 0.86 | 1 | $0.061014 | $0.185132 | $0.124118 | 3.03× |
    | 1.01 | 0 | $0 | $0 | $0 | n/a |

    The first row matches experiment 05, where the threshold was 0.75, and the last row matches
    experiment 06, where it was 1.10. When no task is compared, `winner_usd` is zero, so the CLI reports
    `tax_ratio` as 0 instead of dividing by zero. `total_cost_usd` counts all six selections at every
    threshold.

    ![Raising the threshold turns off full comparisons without changing the selected models](/foundry-cost-aware-model-routing/assets/gif/adaptive.gif)

## Reproduce offline

```bash
cost-router experiment run adaptive --json
```

`experiments/adaptive.yaml` requires at least 6 tasks, a 100% pass rate and selected results that cost
at least 40% less than always using the most expensive candidate. It also sets `max_tax_ratio: 0.01`,
and a full comparison on even one task would go over that [limit](../manual/experiments.md).

??? example "Add up every attempt in both experiments"
    ```bash
    python - <<'PY'
    from router.experiment import load_experiment, run_experiment

    for name in ("ensemble", "adaptive"):
        traces = run_experiment(load_experiment(name)).report.traces
        costs = [a["signals"]["cost_usd"] for t in traces for a in t["attempts"]]
        print(name, len(costs), round(sum(costs), 6))
    PY
    ```

In the [next experiment](07-model-router.md) the router has to pick one model before it sees any check
results.
