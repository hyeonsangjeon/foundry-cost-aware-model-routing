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

!!! note "Cost of the seven failed attempts"
    All six tasks passed, and the selected models cost $0.132801, the same as in experiment 05. That
    is 47.0% less than the $0.250728 for using the most expensive candidate every time. The extra cost
    of comparing candidates went from $0.364011 to $0, because no task had a full comparison. The $0
    doesn't include the seven attempts that failed before another model passed. They cost $0.054893,
    which brings the total for all 13 attempts to $0.187694.

??? info "Full comparisons at each threshold"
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

## Building it with the Foundry API {#foundry-api}

This sample uses a task's value to decide whether to try the candidates in order or call them all at once. Its
`threshold` is the same setting as `compare_min_value` above, and it defaults to 0.75, the value in experiment
05. A task with a lower value goes to three GPT-5.4 deployments [one at a time](01-hero.md#foundry-api),
cheapest first, until an answer passes. Any other task goes to all three
[at the same time](05-ensemble-fanout.md#foundry-api).

```python title="samples/foundry/choose_approach.py"
--8<-- "samples/foundry/choose_approach.py:choose"
```

```bash
# Free, on the stand-in server
python samples/foundry/choose_approach.py
python samples/foundry/choose_approach.py --threshold 0.5

# Makes up to 3 calls to your Azure deployments (billed)
python samples/foundry/choose_approach.py --live
```

```text title="Threshold 0.75"
value:     0.55 (medium)
threshold: 0.75

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept

all 2 calls    $0.000493
```

```text title="Threshold 0.5"
value:     0.55 (medium)
threshold: 0.5

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept
gpt-5.4        passed  $0.016692

all 3 calls    $0.017185
```

Both runs sent the same task, a medium one with a value of 0.55. With the threshold at 0.75 the sample
stopped at the second deployment, and at 0.5 it called `gpt-5.4` too. It kept the answer from
`gpt-5.4-mini` both times, so the lower threshold only added cost. The costs are examples, because the
stand-in server on your machine makes up the token counts. You can read all of
[`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py)
on GitHub, and [Foundry API sample code](../manual/foundry-samples.md) has the installation steps and the
other samples.

In the [next experiment](07-model-router.md) the router has to pick one model before it sees any check
results.
