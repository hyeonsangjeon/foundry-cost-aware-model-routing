# 01 Does every task need the most expensive model?

Instead of always using the most expensive model, we kept the cheapest result that passed every check.
Both strategies passed **100 out of 100 coding tasks**. A cheaper model was enough for 49 of them,
so the cost of the selected results fell **25.5%, from $2.23 to $1.66**.

The five model names are synthetic aliases. We used generated checks and example prices offline, with no live calls (`measured=false`).

## Which model did the work?

The [routing policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml) gives each type of work its own candidates. The counts show how often the router selected each model. The premium baseline always takes the model in the last column.

| Task type | Cheaper selections, in price order | Most expensive selection |
| --- | --- | --- |
| Write code (`generate`) | `mini-fast` 10, `swift-coder` 7 | `balanced-pro` 13 |
| Write tests (`test`) | `mini-fast` 5, `swift-coder` 4 | `balanced-pro` 11 |
| Review (`validate`) | `mini-fast` 4, `balanced-pro` 6 | `deep-reasoner` 8 |
| Plan (`plan`) | `swift-coder` 1, `balanced-pro` 2 | `deep-reasoner` 12 |
| Patch a repo (`repo_patch`) | `swift-coder` 2, `balanced-pro` 2, `deep-reasoner` 6 | `premium-max` 7 |

On `t-0078`, `mini-fast` passed the review checks on the first try. Its projected cost was $0.000293.
The baseline's `deep-reasoner` cost $0.007059, **24.1 times as much**. This was the largest ratio in the run.

On `t-0084`, neither `swift-coder` nor `balanced-pro` compiled. `deep-reasoner` failed tests and lint. Only `premium-max` passed, so both strategies ended up with the same model.

!!! note "What the 25.5% reduction leaves out"
    The CLI adds up **one selection per task**. [Counting every attempt](../manual/projection-results.md#accounting),
    including failures and discarded alternatives, gives **254 attempts costing $3.36**, more than the premium baseline.
    The $0.57 difference in selected costs isn't a reduction in a real bill. The generated checks also guarantee a pass for the last candidate.

??? info "How the 100 decisions break down"
    ![Selections by model, from mini-fast through premium-max: 19, 14, 34, 26 and 7](/foundry-cost-aware-model-routing/assets/gif/hero.gif)

    The bars show selections under routing. The premium baseline actually splits across `balanced-pro` (50), `deep-reasoner` (33) and `premium-max` (17).

    On **74** tasks the router checked candidates in order: 19 passed immediately and 55 after one or more retries.
    On **26** it compared all candidates: 18 had a clear winner and 8 needed a tie broken by policy order.

    | Strategy | Pass rate | Selected cost |
    | --- | ---: | ---: |
    | Cheapest candidate only | 22% | $0.19 |
    | Middle candidate only | 38% | $1.32 |
    | Most expensive candidate only | 100% | $2.23 |
    | Select by check results | 100% | $1.66 |

    The 32 high-risk tasks accounted for $1.23, compared with $0.37 for 42 moderate-risk tasks and $0.06 for 26 low-risk tasks. Grouping the same tasks by difficulty gives $0.63 for 22 hard, $0.86 for 41 medium and $0.17 for 37 easy tasks.

## Reproduce offline

```bash
cost-router hero
cost-router route-once --synth --task-id t-0078
```

`experiments/hero.yaml` requires at least 100 tasks, a 100% pass rate (`coverage`) and at least a 20% reduction in selected cost.
The first command exits nonzero if a check fails. The second shows one decision.
Use the [audit ledger](../manual/ledger.md) to verify all of them later.

[Next: follow five decisions from the first check to the final choice.](02-curated.md)
