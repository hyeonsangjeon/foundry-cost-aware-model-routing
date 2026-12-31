# 05 Calling every candidate {#05-what-it-costs-to-call-every-candidate}

We set up six tasks that more than one model could pass. The router ran every candidate on each task
and kept the cheapest result that passed. Those six results cost $0.13. With the other 14 attempts
added, the total is $0.50, or 3.74 times the cost of the six results (calculated before rounding).

This is an offline simulation. The five model names are placeholders, the rates are examples, and we
wrote the [check results](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/ensemble-fanout-signals.sample.json)
by hand, so no real model was called (`measured=false`).

## Comparing candidates on a test-writing task {#two-models-passed-the-same-test-writing-task}

In [experiment 04](04-no-free-lunch.md), `balanced-pro` was the only model that passed `t-0032`. For
experiment 05 we changed the check results so that `swift-coder` passes it as well.

| Candidate on `t-0032` | Check result | Projected cost |
| --- | --- | ---: |
| `mini-fast` | Failed compilation and tests | $0.000796 |
| `swift-coder` | Passed, and **selected** as the cheaper of the two | $0.002061 |
| `balanced-pro` | Passed, but costs more than `swift-coder` | $0.010589 |
| All three | One result kept | $0.013446 |

Calling only `balanced-pro` costs 5.14 times as much as calling only `swift-coder`, and calling all
three costs 6.52 times as much. On this task, going straight to `balanced-pro` would have been cheaper
than running the comparison that found `swift-coder`.

The same rule chose a different model for `t-0024`, a repository patch. `swift-coder` and
`balanced-pro` failed the tests, while `deep-reasoner` and `premium-max` both passed. The router kept
`deep-reasoner` because it comes before `premium-max` in price order.

!!! note "What the 47.0% reduction counts"
    Using the most expensive candidate on all six tasks costs $0.250728. The six selected results
    cost $0.132801, which is 47.0% less. That leaves out $0.364011 for the candidates we ran and
    didn't select. With them the total is $0.496812, nearly twice the cost of using the most expensive
    candidate every time. All six tasks pass either way, and these checks can't show whether the
    comparison gave us better answers.

??? example "All six selections and the cost of the other candidates"
    | Task | Selected model | Selected only | All candidates | Difference |
    | --- | --- | ---: | ---: | ---: |
    | `t-0003` Patch | `balanced-pro` | $0.032793 | $0.179844 | $0.147051 |
    | `t-0007` Plan | `balanced-pro` | $0.029368 | $0.088090 | $0.058722 |
    | `t-0015` Review | `balanced-pro` | $0.004946 | $0.013976 | $0.009030 |
    | `t-0032` Write tests | `swift-coder` | $0.002061 | $0.013446 | $0.011385 |
    | `t-0024` Patch | `deep-reasoner` | $0.061014 | $0.185132 | $0.124118 |
    | `t-0036` Write code | `swift-coder` | $0.002619 | $0.016324 | $0.013705 |

    ![Across the six tasks, swift-coder was selected twice, balanced-pro three times and deep-reasoner once](/foundry-cost-aware-model-routing/assets/gif/ensemble.gif)

    The diagram shows all five model names, although each task has only three or four candidates. On
    the separate [100-task workload](01-hero.md), calling every candidate on every task
    (`all_ensemble`) costs $4.23, and always using the most expensive one costs $2.23. Both pass all
    100 tasks.

## Reproduce offline

```bash
cost-router experiment run ensemble --json
cost-router replay --signals samples/responses/ensemble-fanout-signals.sample.json
```

In each task's trace, `cost_usd` is the cost of the selected model alone. Running every candidate is
called a fan-out in the code, and its cost is in `summary.fanout`. There, `fanout_usd` is the total for
all candidates and `winner_usd` is the total for the selected ones. Dividing the first by the second
gives `tax_ratio` (3.74×), and subtracting gives the extra cost, `ensemble_tax_usd`. These
[fan-out metrics](../manual/metrics.md) count only tasks that ran in `compare` mode, which here is all
six.

To pass, the run needs at least 6 tasks, a 100% pass rate and selected results that cost at least 40%
less than always using the most expensive candidate. Those limits are set in
`experiments/ensemble.yaml`. You can also look at this experiment in the
[demo](/foundry-cost-aware-model-routing/demo/?run=1).

## Building it with the Foundry API {#foundry-api}

Model Router picks one model for each request. If you want answers from three models to the same prompt,
you have to send three requests, and you pay for all three even if you use only one answer. This sample
sends the prompt to three deployments at the same time and keeps the cheapest answer that passes the
task's tests. The three model names are real and have nothing to do with the placeholders in the table
above.

```python title="samples/foundry/call_in_parallel.py"
--8<-- "samples/foundry/call_in_parallel.py:parallel"
```

```bash
# Free, on the stand-in server
python samples/foundry/call_in_parallel.py

# Makes 3 calls to your Azure deployments (billed)
python samples/foundry/call_in_parallel.py --live
```

```text title="Output from the stand-in server"
Making 3 calls at the same time.

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept
gpt-5.4        passed  $0.016692

kept           $0.000410
all 3 calls    $0.017185
```

`kept` is the cost of the one answer the sample keeps, and `all 3 calls` adds up all three costs before
rounding. The stand-in server runs on your own machine and makes up the token counts, so neither amount is
a real cost. The full file is
[`call_in_parallel.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py),
and [Foundry API sample code](../manual/foundry-samples.md) explains how to install the samples and create
the deployments.

The [next experiment](06-fanout-dial.md) uses the same six tasks but stops at the first model that
passes.
