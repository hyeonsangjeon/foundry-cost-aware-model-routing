# 07 Picking once versus checking first

We took the 100 coding tasks from [experiment 01](01-hero.md) and compared two approaches. One picks a
single model before it sees any check results, and it passed 52% of the tasks. The other checks each
result before accepting it, and it passed 100%. Three of the tasks that the single pick missed would
have passed on the first try with a cheaper model.

The single pick is a generic rule that we simulated, so its result says nothing about any particular
product. The model names are placeholders, the check results are generated, and no real model was
called (`measured=false`).

## Two tasks the single pick missed

The single pick is based on the task value, which is estimated from a task's difficulty, size and type.
Both tasks below have a value of 0.55 and the same three candidates, so the pick was the middle one,
`swift-coder`, both times.

| Task | Pick once (`single_call`) | Check before accepting (`mix`) |
| --- | --- | --- |
| `t-0002` Write code | `swift-coder` failed compilation and lint, and there was no second attempt. | `mini-fast` failed lint and `swift-coder` failed too, then `balanced-pro` passed. |
| `t-0016` Write tests | `swift-coder` failed compilation, and there was no second attempt. | `mini-fast` passed on the first try, so `swift-coder` wasn't needed. |

The single pick missed 48 tasks in total. Checking before accepting passed 45 of them after one or more
retries and the other 3 on the first try. The two approaches differ in which model they start with as
well as in whether they can retry.

!!! note "Cost of the extra 48 percentage points"
    The single picks cost $1.59. The results selected after checking cost $1.66, which is 4.5% more, but
    that leaves out the attempts that failed or weren't selected. All 254 attempts together cost $3.36.
    The 100% also depends on the sample data, in which the last candidate for each task type always
    passes. A real model gives no such guarantee.

??? info "Models selected on the 100 tasks"
    `single_call` puts the `N` candidates in price order, counts from zero and takes the one at position
    `min(floor(value × N), N − 1)`, where `value` is the task value. `mix` tried candidates in order on
    74 tasks and compared all of them on the other 26.

    | Placeholder model | Picked once | Of those, passed | Selected after checking, all passed |
    | --- | ---: | ---: | ---: |
    | `mini-fast` | 31 | 12 | 19 |
    | `swift-coder` | 23 | 7 | 14 |
    | `balanced-pro` | 20 | 11 | 34 |
    | `deep-reasoner` | 19 | 15 | 26 |
    | `premium-max` | 7 | 7 | 7 |

    ![The single pick passes 52 of 100 simulated tasks, and checking before accepting passes all 100](/foundry-cost-aware-model-routing/assets/gif/model-router.gif)

    For comparison, always using the cheapest candidate passes 22% of the tasks for $0.19, and always
    using the most expensive one passes 100% for $2.23. [Calling every candidate](05-ensemble-fanout.md)
    also passes 100%, for $4.23. The [demo](/foundry-cost-aware-model-routing/demo/?run=1) shows all five
    approaches side by side.

## Scoring a saved list of choices {#measurement-adapter}

The CLI can also score a list of model choices made somewhere else. `cost-router foundry router --json`
reads an [example list](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-choices.sample.json)
offline. The list uses `balanced-pro` twice, `deep-reasoner` twice and `premium-max` once. On the
[five tasks from experiment 02](02-curated.md), those choices give 5 passes for $0.127136, and the
single pick gives 3 passes for $0.087030.

In the output, `labels.decisions=recorded` means that the choices came from a saved list. The costs and
passes are calculated offline, like everything else on this page. If a task has no saved choice, or the
saved name isn't one of its candidates, the command falls back to the single pick for that task.
[Experiment 09](09-live-routing-proof.md) shows which models a real deployment answered with.

## Reproduce offline

```bash
cost-router experiment run single-call --json
cost-router route-once --synth --task-id t-0002
```

The first command lists both approaches under `summary.strategies`, as `single_call` and `mix`, and the
second shows each attempt on `t-0002`. `experiments/single-call.yaml` requires at least 100 tasks, a 100%
pass rate for `mix` and selected results that cost at least 20% less than always using the most expensive
candidate. The pass rate of `mix` also has to be at least 30 percentage points above the single pick
(`min_escalation_gain: 0.30`).

## Building it with the Foundry API {#foundry-api}

This sample uses the same formula as `single_call` to pick one deployment, and calls only that one. The
formula is a rule of our own, based on the difficulty we wrote down for each task. Azure's Model Router
doesn't work this way. It reads the prompt to choose a model.
[`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)
shows how to call the router.

```python title="samples/foundry/pick_once.py"
--8<-- "samples/foundry/pick_once.py:pick"
```

```bash
# Free, on the stand-in server
python samples/foundry/pick_once.py --task toll-schedule \
  --candidates gpt-5.4-nano,gpt-5.4-mini

# Makes one call to your Azure deployment (billed)
python samples/foundry/pick_once.py --task toll-schedule \
  --candidates gpt-5.4-nano,gpt-5.4-mini --live
```

```text title="Output from the stand-in server"
difficulty: hard
value:      0.85
picked:     gpt-5.4-mini from gpt-5.4-nano, gpt-5.4-mini

answered:   gpt-5.4-mini
result:     failed, and there is no second attempt
cost:       $0.000785
```

The task value of 0.85 times two candidates is 1.7, which rounds down to 1. Counting from zero, that's
`gpt-5.4-mini`. Its answer failed the tests, and the run ended there without trying another deployment. The
stand-in server on your machine sent wrong code for this task on purpose, and the cost comes from token
counts it made up, so this doesn't show how well the real `gpt-5.4-mini` does or what it costs.
[`pick_once.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/pick_once.py)
has the complete code, and the other ways to choose a model are in
[Foundry API sample code](../manual/foundry-samples.md#approaches).

Checking and retrying passed more tasks, but every retry adds to the wait. The
[next experiment](08-arena.md) works out how much it adds on a single patch.
