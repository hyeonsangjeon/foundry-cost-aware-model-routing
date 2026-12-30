# 04 What if only the most expensive model passes?

We kept all the models and wrote six hard cases where only the most expensive candidate for each task passed.
The router passed **6 out of 6**, but the selected results still cost **$0.24**, just like choosing the top model up front.
Reporting any saving here would be a bug.

The model names are synthetic aliases. We set the [check results](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/hard-tasks-signals.sample.json) by hand and made no live calls (`measured=false`). These aren't observations about how real models handle hard tasks.

## Three different models counted as premium

All six tasks scored at least 0.85, above the 0.75 threshold for `compare` mode. The router checked
**every candidate** rather than stopping at the first pass. Every cheaper candidate failed tests;
the first also failed compilation.

| Task | Models that failed | Only model to pass | Selected cost |
| --- | --- | --- | ---: |
| `t-0007` Plan | `swift-coder`, `balanced-pro` | `deep-reasoner` | $0.052828 |
| `t-0036` Write code | `mini-fast`, `swift-coder` | `balanced-pro` | $0.012747 |
| `t-0032` Write tests | `mini-fast`, `swift-coder` | `balanced-pro` | $0.010589 |
| `t-0015` Review | `mini-fast`, `balanced-pro` | `deep-reasoner` | $0.008658 |
| `t-0024` Patch a repo | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.083925 |
| `t-0029` Patch a repo | `swift-coder`, `balanced-pro`, `deep-reasoner` | `premium-max` | $0.068038 |

`balanced-pro` was the last resort for writing code and tests. On both repository patches it was only the second candidate, and even `deep-reasoner` failed.

!!! note "0.0% saved on the selected results"
    The six selections cost **$0.236785**. Pricing **all 20 attempts** gives $0.466504.
    Both strategies selected the same models, but the router also evaluated 14 candidates it didn't keep.

??? example "Compare the cheapest-only strategy"
    ![The cheapest candidates pass none of the six tasks. The two selected-cost bars are equal.](/foundry-cost-aware-model-routing/assets/gif/limits.gif)

    Taking just the cheapest candidate for each task costs $0.020124, but not one passes. [Experiment 03](03-coverage-cliff.md) removed expensive candidates; here they remain available and the router needs them every time.

## Reproduce offline

```bash
cost-router experiment run limits
cost-router replay --signals samples/responses/hard-tasks-signals.sample.json
```

`experiments/limits.yaml` requires at least 6 tasks and a 100% pass rate. Both `min_delta_pct` and `max_delta_pct` are **0.0**. The `savings_ceiling` check fails if a change to the inputs or calculation produces a positive saving.

[Next: when several models pass, how much does it cost to compare them all?](05-ensemble-fanout.md)
