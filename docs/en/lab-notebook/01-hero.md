# 01 Trying the cheapest model first

We ran 100 coding tasks two ways. The baseline always used the most expensive model listed for that type
of task. Our router kept the cheapest answer that passed every check, and on most tasks it got there by
starting with the cheapest candidate and moving up when one failed. All 100 tasks passed both ways. A
cheaper model was enough for 49 of them, so the selected models cost 25.5% less, $1.66 instead of $2.23.

This is an offline simulation, and no model was called (`measured=false`). The five model names are made
up, the check results are generated and the token rates are examples.

## Selected models by task type

Each type of task has its own list of candidates in the [routing policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml).
The table counts how often the router selected each one. The baseline always uses the model in the last column.

| Task type | Cheaper models selected, in price order | Most expensive model selected |
| --- | --- | --- |
| Write code (`generate`) | `mini-fast` 10, `swift-coder` 7 | `balanced-pro` 13 |
| Write tests (`test`) | `mini-fast` 5, `swift-coder` 4 | `balanced-pro` 11 |
| Review (`validate`) | `mini-fast` 4, `balanced-pro` 6 | `deep-reasoner` 8 |
| Plan (`plan`) | `swift-coder` 1, `balanced-pro` 2 | `deep-reasoner` 12 |
| Patch a repo (`repo_patch`) | `swift-coder` 2, `balanced-pro` 2, `deep-reasoner` 6 | `premium-max` 7 |

The largest cost ratio was on the review task `t-0078`. `mini-fast` passed on the first try at a projected
cost of $0.000293. The baseline used `deep-reasoner` at $0.007059, which is 24.1 times as much.

On the repository patch `t-0084`, both approaches ended up with the same model. `swift-coder` and
`balanced-pro` failed the compile check, `deep-reasoner` failed tests and lint, and only `premium-max` passed.

!!! note "Attempts the 25.5% doesn't count"
    The CLI adds up only the cost of the model selected for each task. The router also tried candidates that
    failed or weren't chosen. If you [count every attempt](../manual/projection-results.md#accounting), there
    are 254 of them and they cost $3.36, which is more than the baseline. So the $0.57 difference isn't money
    saved on a real bill. The generated checks also let the most expensive candidate pass every time, so both
    approaches were bound to reach 100%.

??? info "How the 100 decisions break down"
    ![Tasks per selected model: mini-fast 19, swift-coder 14, balanced-pro 34, deep-reasoner 26 and premium-max 7](/foundry-cost-aware-model-routing/assets/gif/hero.gif)

    The bars count the router's selections. The baseline didn't use a single model either, because the most
    expensive candidate depends on the task type. It used `balanced-pro` on 50 tasks, `deep-reasoner` on 33
    and `premium-max` on 17.

    On 74 tasks the router tried candidates in price order. The first one passed on 19 of them, and the other
    55 took at least one retry. On the remaining 26 tasks it compared all the candidates. One model scored
    highest in 18 of those comparisons, and the other 8 were ties that went to the model listed first in the
    policy.

    | Approach | Pass rate | Selected cost |
    | --- | ---: | ---: |
    | Cheapest candidate only | 22% | $0.19 |
    | Middle candidate only | 38% | $1.32 |
    | Most expensive candidate only | 100% | $2.23 |
    | Router, selecting by check results | 100% | $1.66 |

    Of the $1.66, the 32 high-risk tasks account for $1.23, the 42 moderate-risk tasks for $0.37 and the 26
    low-risk tasks for $0.06. Split by difficulty, it's $0.63 for 22 hard tasks, $0.86 for 41 medium ones and
    $0.17 for 37 easy ones.

## Reproduce offline

```bash
cost-router hero
cost-router route-once --synth --task-id t-0078
```

The first command repeats the experiment and checks it against `experiments/hero.yaml`, which requires at
least 100 tasks, a 100% pass rate (`coverage`) and a selected cost at least 20% below the baseline. It exits
with a nonzero code if any of these fails. The second command shows how a single task was decided. If you
want to verify all the decisions afterwards, record them in an [audit ledger](../manual/ledger.md).

## Building it with the Foundry API {#foundry-api}

This sample sends a task to the cheapest deployment first and moves on to the next one only when the returned
code fails the task's tests. Experiment 01 used made-up models and prepared check results. Here the
candidates are deployments of real models, and the sample runs the tests on every reply. The default
candidates are `gpt-5.4-nano`, `gpt-5.4-mini` and `gpt-5.4`. If your deployments have other names, list them in
`--candidates`, cheapest first.

```python title="samples/foundry/try_in_order.py"
--8<-- "samples/foundry/try_in_order.py:loop"
```

```bash
python samples/foundry/try_in_order.py          # free, on the stand-in server
python samples/foundry/try_in_order.py --live   # calls your Azure deployments (billed)
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

Making up to 3 calls, one after another.

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410

all attempts   $0.000493
```

The answers and token counts come from a small stand-in server on your own machine, so these costs are only
examples. The full file is
[`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py).
For setup and the other samples, see [Foundry API sample code](../manual/foundry-samples.md).

The next note, [Following five routing decisions](02-curated.md), goes through five tasks from the first
check to the final choice.
