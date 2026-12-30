# 06 Stopping at the first pass kept all six choices

We changed just one setting from [05](05-ensemble-fanout.md). Instead of comparing every candidate,
the router tried them in price order and stopped at the first pass. It made **13 attempts instead of 20**
and picked the same model as before on every task.

We reused the same synthetic aliases, fixed checks and example prices offline. There were no live calls (`measured=false`).

## Which candidates could we skip?

The router compares all candidates when a task's score reaches `compare_min_value` and it has at least two candidates.
Raising that threshold from **0.75 to 1.10** put it above the maximum score of 1.00.
Each row now ends at the first model that passed.

| Task (score) | Tried in order, ending with the selection | No longer tried |
| --- | --- | --- |
| `t-0003` (0.75) | `swift-coder` → **`balanced-pro`** | `deep-reasoner`, `premium-max` |
| `t-0007` (0.85) | `swift-coder` → **`balanced-pro`** | `deep-reasoner` |
| `t-0015` (0.85) | `mini-fast` → **`balanced-pro`** | `deep-reasoner` |
| `t-0032` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0036` (0.85) | `mini-fast` → **`swift-coder`** | `balanced-pro` |
| `t-0024` (1.00) | `swift-coder` → `balanced-pro` → **`deep-reasoner`** | `premium-max` |

Why didn't the choices change? Comparing all candidates broke ties in favor of the cheapest passing model. Trying them in price order finds that same model first. On `t-0024` it still took **three attempts**.

!!! note "Zero comparison cost doesn't mean zero retries"
    The extra cost of comparing candidates fell from **$0.364011 to $0**. All six tasks still passed,
    and the selected results still cost **$0.132801**, 47.0% below the $0.250728 premium baseline.
    But the seven failed attempts in the ordered routes cost another $0.054893.
    Counting all 13 attempts gives **$0.187694**.

??? info "Where the comparison count drops from six to five to one to zero"
    Difficulty, patch size and task type determine the scores here. These are the four thresholds
    in the [demo](/foundry-cost-aware-model-routing/demo/?run=1). Only tasks in `compare` mode contribute to the dollar columns and ratio below.

    | Threshold | Tasks compared | Selected (`winner_usd`) | All candidates | Extra cost | All / selected |
    | ---: | ---: | ---: | ---: | ---: | ---: |
    | 0.00 | 6 | $0.132801 | $0.496812 | $0.364011 | 3.74× |
    | 0.76 | 5 | $0.100008 | $0.316968 | $0.216960 | 3.17× |
    | 0.86 | 1 | $0.061014 | $0.185132 | $0.124118 | 3.03× |
    | 1.01 | 0 | $0 | $0 | $0 | — |

    The first row matches 05 at 0.75. The last matches 06 at 1.10. With no comparisons,
    `winner_usd` is zero and the CLI reports `tax_ratio` as 0 rather than dividing by zero.
    `total_cost_usd` still counts all six selections.

    ![Raising the threshold turns off full comparisons without changing the selected model](/foundry-cost-aware-model-routing/assets/gif/adaptive.gif)

## Reproduce offline

```bash
cost-router experiment run adaptive --json
```

`experiments/adaptive.yaml` requires at least 6 tasks, a 100% pass rate and at least a 40% reduction in selected cost. It also sets `max_tax_ratio: 0.01`. A full comparison would push the ratio over that [limit](../manual/experiments.md).

??? example "Count every attempt in both runs"
    ```bash
    python - <<'PY'
    from router.experiment import load_experiment, run_experiment

    for name in ("ensemble", "adaptive"):
        traces = run_experiment(load_experiment(name)).report.traces
        costs = [a["signals"]["cost_usd"] for t in traces for a in t["attempts"]]
        print(name, len(costs), round(sum(costs), 6))
    PY
    ```

[Next: what if the router must choose once, before it sees any checks?](07-model-router.md)
