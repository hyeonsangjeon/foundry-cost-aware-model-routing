# 02 Following five routing decisions

We cut the 100 tasks from experiment 01 down to five and wrote their check results by hand, to keep each
decision short enough to follow. On two of the tasks `mini-fast` passed on the first try. The other three
went to `balanced-pro`. On two of those, cheaper candidates had failed first, and the third was a tie.

The model names are made up, and the router read [prepared check results](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/routing-signals.sample.json)
instead of calling a model (`measured=false`). The task descriptions only help you tell the examples apart.
No code was generated or graded.

## Checks and selected models by task {#what-happened-on-each-task}

| Task | What the checks showed | Selected model | Selected cost |
| --- | --- | --- | ---: |
| `t-0001` Write `slugify` | The first candidate passed every check. | `mini-fast` | $0.000487 |
| `t-0003` Patch `parse_duration` | `swift-coder` failed compilation and tests. The other three models tied. | `balanced-pro` | $0.032793 |
| `t-0004` Plan pagination for `GET /orders` | `swift-coder` failed tests and the next candidate passed. | `balanced-pro` | $0.014663 |
| `t-0005` Review retry delays | The first candidate passed every check. | `mini-fast` | $0.000215 |
| `t-0006` Write tests for `merge_intervals` | `mini-fast` and `swift-coder` both failed tests and the third candidate passed. | `balanced-pro` | $0.006880 |

On four of the tasks the router tried candidates in price order and stopped at the first one that passed.
`t-0003` went differently. The router gives each task a value based on its difficulty, size and type, and
compares all the candidates when that value reaches a [threshold](../manual/concept.md) of 0.75. This patch
reached it, so all four candidates were checked. `balanced-pro`, `deep-reasoner` and `premium-max` all
passed. The tie went to the one listed first in the policy, `balanced-pro`, which was also the cheapest of
the three.

!!! note "Selected cost and the cost of all 11 attempts"
    The five selected models cost $0.055038. That's 56.7% below the baseline of always using the most
    expensive candidate, which comes to $0.127136. All 11 attempts together cost $0.206954, more than the
    baseline. The saving on selected models is larger than in [experiment 01](01-hero.md), but the number of
    tasks, the mix of tasks and the checks are all different, so we can't say which of them caused it.

??? example "Tasks with the largest cost differences"
    ![Of the five tasks, two passed on the first try, two passed after retries and one was a tie](/foundry-cost-aware-model-routing/assets/gif/curated.gif)

    As a ratio, the largest difference was on `t-0005`, where `deep-reasoner` at $0.005121 cost 23.8 times as
    much as `mini-fast`. In dollars it was on `t-0003`. Choosing `balanced-pro` instead of `premium-max` there
    accounts for $0.049188 of the $0.072098 total difference.

## Reproduce offline

```bash
cost-router experiment run curated
cost-router replay --json
```

The first command checks the run against `experiments/curated.yaml`, which requires at least 3 tasks, a 100%
pass rate and a selected cost at least 30% below the baseline. The second prints every decision. `attempts`
lists the candidates that were checked and `chosen` is the one selected. `reason` says whether it passed on
the first try (`clean-first`), passed after others failed (`escalated`) or won a tie (`tie-broken`). Don't
add `--synth` here, because it generates different check results for the same task IDs.

## Building it with the Foundry API {#foundry-api}

For experiment 02 we decided in advance which candidates would pass. When a deployment sends you code, you have
to run it to find out whether it passes. This sample sends one of the tasks from experiments 11–13 to a
deployment and runs the returned code against that task's tests on your machine. `passed` is `True` if all the
tests pass within 15 seconds, `None` if the reply is empty and `False` otherwise. The returned code runs
with your permissions, so if someone else wrote the prompt, run the sample in a container.

```python title="samples/foundry/grade_code.py"
--8<-- "samples/foundry/grade_code.py:grade"
```

```bash
# Free, on the stand-in server
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4

# Calls your Azure deployment (billed)
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4 --live
```

```text
answered: gpt-5.4-mini
passed:   False
detail:   toll_schedule([(0, 4, 2), (2, 6, 5)], [(0, 6)]) == [28], expected [24]

answered: gpt-5.4
passed:   True
detail:   PASS
```

The first answer failed a test by returning 28 instead of 24. Both answers came from the stand-in server, a
small program on your own machine that replies in place of Azure. It sends wrong code for `gpt-5.4-mini` here on
purpose, so the result says nothing about the real model. You can read all of
[`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py)
on GitHub and find the setup steps in [Foundry API sample code](../manual/foundry-samples.md).

In the [next experiment](03-coverage-cliff.md) we took two expensive models out of the policy and ran the
100 tasks again.
