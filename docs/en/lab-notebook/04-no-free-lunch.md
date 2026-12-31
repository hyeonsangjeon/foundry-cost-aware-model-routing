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

## Building it with the Foundry API {#foundry-api}

When only the last candidate passes, trying the candidates in price order still means calling all of them, and
you pay for the failed answers too. The code below works out the cost of one reply from its token counts and a
rate card. The commands run the [sample on the experiment 01 page](01-hero.md#foundry-api), which uses this code
to price every attempt and adds up the costs.

```python title="samples/foundry/calculate_cost.py"
--8<-- "samples/foundry/calculate_cost.py:price"
```

```bash
# Free, on the stand-in server
python samples/foundry/try_in_order.py --task toll-schedule

# Calls your Azure deployments (billed)
python samples/foundry/try_in_order.py --task toll-schedule --live
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

Making up to 3 calls, one after another.

gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785
gpt-5.4        passed  $0.018442

all attempts   $0.019444
```

If you count only the selected model, as we did for the saving in experiment 04, the cost is $0.018442. The two
failed attempts bring it to $0.019444 (added up before rounding). The task and the models aren't the ones in the
table above. The stand-in server, a small program on your own machine, makes up the token counts, so these
aren't real costs. The cost function is in
[`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py),
and the loop that tries the candidates is in [`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py).
[Foundry API sample code](../manual/foundry-samples.md) lists the other samples.

The next note, [Calling every candidate](05-ensemble-fanout.md), covers tasks that more than
one candidate can pass.
