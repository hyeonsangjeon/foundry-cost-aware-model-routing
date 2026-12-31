# 04 Routing six hard tasks {#04-six-tasks-where-routing-saved-nothing}

We set up six hard tasks so that only the most expensive candidate passed each one. The router had every
model available and passed all six, but the models it selected cost $0.24, the same as the baseline of
always using the most expensive candidate.

The model names are made up. We wrote the [check results](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/hard-tasks-signals.sample.json)
by hand and didn't call a model (`measured=false`), so this doesn't show how real models do on hard tasks.

## Check results for each task {#the-most-expensive-candidate-depends-on-the-task-type}

The router gives each task a value based on its difficulty, size and type. All six came out at 0.85 or higher,
above the 0.75 threshold for `compare` mode, so the router checked every candidate instead of stopping at the
first pass. The cheaper candidates all failed tests, and the cheapest one on each task failed compilation as
well.

| Task | Models that failed | Only model that passed | Selected cost |
| --- | --- | --- | ---: |
| `t-0007` Plan | `swift-coder`, `balanced-pro` | `deep-reasoner` | $0.052828 |
| `t-0036` Write code | `mini-fast`, `swift-coder` | `balanced-pro` | $0.012747 |
| `t-0032` Write tests | `mini-fast`, `swift-coder` | `balanced-pro` | $0.010589 |
| `t-0015` Review | `mini-fast`, `balanced-pro` | `deep-reasoner` | $0.008658 |
| `t-0024` Patch a repo | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.083925 |
| `t-0029` Patch a repo | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.068038 |

For writing code and tests, `balanced-pro` is the most expensive candidate. For a repository patch it's only
the second in line. It failed both patches here, and so did `deep-reasoner`, the third.

!!! note "Cost of all 20 attempts"
    On each task the router and the baseline selected the same model. Both come to $0.236785, so the saving on
    selected cost is 0.0%. The router also checked 14 candidates it didn't keep. With those included, the 20
    attempts cost $0.466504.

??? example "Using only the cheapest candidate"
    ![The cheapest candidates pass none of the six tasks. The selected cost is the same for the router and the most expensive candidates.](/foundry-cost-aware-model-routing/assets/gif/limits.gif)

    Using the cheapest candidate on every task costs $0.020124 in total, and none of the six tasks pass. In
    [experiment 03](03-coverage-cliff.md) we had taken two expensive models out of the policy. Here they were
    available, and every task needed its most expensive candidate.

## Reproduce offline

```bash
cost-router experiment run limits
cost-router replay --signals samples/responses/hard-tasks-signals.sample.json
```

The first command checks the run against `experiments/limits.yaml`, which requires at least 6 tasks and a
100% pass rate. The file also sets `min_delta_pct` and `max_delta_pct` to 0.0, so the selected models have
to cost the same as the baseline. A saving on these tasks would be a bug, and the `savings_ceiling` check
fails if a change to the inputs or the calculation produces one. The second command lists the model selected
for each task.

The next note, [Calling every candidate](05-ensemble-fanout.md), covers tasks that more than
one candidate can pass.
