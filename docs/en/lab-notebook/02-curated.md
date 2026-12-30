# 02 Why did the same model win three times?

We replaced the 100 generated cases with five tasks whose checks we wrote by hand.
`mini-fast` passed twice on the first try. `balanced-pro` got the other three tasks,
but for different reasons: two needed retries and one was a tie.

The model names are synthetic aliases. We read [fixed check results](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/routing-signals.sample.json) offline and made no live calls (`measured=false`). The task descriptions help identify the examples; no code was generated or graded.

## Five decisions you can trace

| Task | What the checks showed | Selected model | Selected cost |
| --- | --- | --- | ---: |
| `t-0001` Write `slugify` | The first candidate passed every check. | `mini-fast` | $0.000487 |
| `t-0003` Patch `parse_duration` | `swift-coder` failed compilation and tests. Three other models tied. | `balanced-pro` | $0.032793 |
| `t-0004` Plan pagination for `GET /orders` | `swift-coder` failed tests. The next candidate passed. | `balanced-pro` | $0.014663 |
| `t-0005` Review retry delays | The first candidate passed every check. | `mini-fast` | $0.000215 |
| `t-0006` Test `merge_intervals` | `mini-fast` and `swift-coder` both failed tests. The third candidate passed. | `balanced-pro` | $0.006880 |

Why compare all four candidates on `t-0003`? The patch met the [comparison threshold](../manual/concept.md) of 0.75.
`balanced-pro`, `deep-reasoner` and `premium-max` all passed. Policy order broke the tie in favor of the
least expensive of the three. On the other four tasks the router stopped at the first pass.

!!! note "Five passes, two different totals"
    The selected models cost **$0.055038**, **56.7%** below the $0.127136 for always choosing the most expensive candidate.
    Pricing all 11 attempts instead gives **$0.206954**. The sample size, task mix and checks all changed
    from [01](01-hero.md), so we can't attribute the larger percentage to any one of them.

??? example "Which task made the biggest difference?"
    ![Two first-try passes, two retries and one tie across the five tasks](/foundry-cost-aware-model-routing/assets/gif/curated.gif)

    The largest **ratio** came from `t-0005`: `deep-reasoner` at $0.005121 cost 23.8 times as much as `mini-fast`. The largest **dollar difference** came from `t-0003`: choosing `balanced-pro` instead of `premium-max` accounted for $0.049188 of the $0.072098 gap.

## Reproduce offline

```bash
cost-router experiment run curated
cost-router replay --json
```

`experiments/curated.yaml` requires at least 3 tasks, a 100% pass rate and at least a 30% reduction in selected cost.
In the second command, compare `attempts` with `chosen`. Look for `clean-first`, `escalated` and `tie-broken` in `reason`.
Leave off `--synth`: it generates different results for the same task IDs.

[Next: if a cheaper model often passes, can we remove the expensive ones altogether?](03-coverage-cliff.md)
