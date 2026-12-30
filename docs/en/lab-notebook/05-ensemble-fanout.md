# 05 What if we count every candidate?

We let several models pass each of six tasks and compared all the candidates.
The six selected results cost **$0.13**. Counting the other 14 attempts brought the projected cost
to **$0.50**, or **3.74 times** the cost of the selections alone.

The five model names are synthetic aliases. We used [hand-written checks](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/ensemble-fanout-signals.sample.json) and example rates offline, with no live calls (`measured=false`).

## Two models passed the same test-writing task

In [04](04-no-free-lunch.md), only `balanced-pro` could pass `t-0032`. This time we changed the checks so `swift-coder` could pass too.

| Candidate on `t-0032` | Check result | Projected cost |
| --- | --- | ---: |
| `mini-fast` | Failed compilation and tests | $0.000796 |
| `swift-coder` | **Selected** as the cheaper of two passes | $0.002061 |
| `balanced-pro` | Passed, but ranked after `swift-coder` | $0.010589 |
| All three | One result kept | **$0.013446** |

`balanced-pro` alone cost 5.14 times as much as `swift-coder`. Comparing all three cost **6.52 times** as much.
Choosing a cheaper result didn't make the comparison cheap.

The same rule chose a different model on patch `t-0024`. `swift-coder` and `balanced-pro` failed tests.
`deep-reasoner` tied with `premium-max` and won because it came first in price order.

!!! note "Which total is 47.0% lower?"
    Choosing the most expensive model up front costs **$0.250728** for six tasks. The six selections cost **$0.132801**, 47.0% less.
    Add **$0.364011** for the unselected candidates and the total is **$0.496812**, nearly twice the baseline.
    All six tasks passed either way. These checks don't measure any improvement in answer quality.

??? example "All six selections and the cost of the other candidates"
    | Task | Selected model | Selected only | All candidates | Difference |
    | --- | --- | ---: | ---: | ---: |
    | `t-0003` Patch | `balanced-pro` | $0.032793 | $0.179844 | $0.147051 |
    | `t-0007` Plan | `balanced-pro` | $0.029368 | $0.088090 | $0.058722 |
    | `t-0015` Review | `balanced-pro` | $0.004946 | $0.013976 | $0.009030 |
    | `t-0032` Write tests | `swift-coder` | $0.002061 | $0.013446 | $0.011385 |
    | `t-0024` Patch | `deep-reasoner` | $0.061014 | $0.185132 | $0.124118 |
    | `t-0036` Write code | `swift-coder` | $0.002619 | $0.016324 | $0.013705 |

    ![The six choices split between swift-coder twice, balanced-pro three times and deep-reasoner once](/foundry-cost-aware-model-routing/assets/gif/ensemble.gif)

    The diagram shows the five aliases across the workload. Each task has three or four candidates, not five. On the separate [100-task workload](01-hero.md), comparing every candidate on every task (`all_ensemble`) costs $4.23 versus $2.23 for premium alone. Both pass all 100.

## Reproduce offline

```bash
cost-router experiment run ensemble --json
cost-router replay --signals samples/responses/ensemble-fanout-signals.sample.json
```

Each trace's `cost_usd` prices the selection alone. In `summary.fanout`, divide `fanout_usd` by `winner_usd`
for the ratio (`tax_ratio`, **3.74×**). Subtract instead for the extra cost (`ensemble_tax_usd`).
These [fan-out metrics](../manual/metrics.md) count only `compare` tasks. All six qualified.

`experiments/ensemble.yaml` requires at least 6 tasks, a 100% pass rate and at least a 40% reduction in **selected** cost. [Inspect the selections in the demo](/foundry-cost-aware-model-routing/demo/?run=1).

[Next: would stopping at the first pass change any of the six choices?](06-fanout-dial.md)
