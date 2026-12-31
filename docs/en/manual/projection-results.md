# Offline results

In experiment 01 the default policy passed all 100 synthetic tasks. The premium baseline, which used
the most expensive candidate for every task, passed them all too, at a projected cost of $2.23.
Counting only the model selected for each task, the default policy cost $1.66, or 25.5% less.
Counting all 254 attempts, it cost $3.36, more than the baseline. The comparison depends on what you
count, so this page lists both totals for every experiment.

## Experiments 01–08 { #results }

These are projections from placeholder models and example rates (`measured=false`), and the same
input gives the same result every time. Each row links to the notes for that experiment. Fan-out
means checking every candidate for a task, and ordered checks stop at the first pass.

The last column adds up every attempt made by the approach to the right of the arrow, including
failures and answers that weren't used. The selected cost is already part of that total, so don't
add the two. Percentages are calculated before rounding.

| Comparison | Tasks passed | Selected cost, USD | All attempts, USD |
| --- | --- | --- | --- |
| [01 Premium → default policy](../lab-notebook/01-hero.md) | Both 100/100 | $2.23 → $1.66 (−25.5%) | 254 for $3.36 |
| [02 Premium → default policy, five tasks](../lab-notebook/02-curated.md) | Both 5/5 | $0.13 → $0.06 (−56.7%) | 11 for $0.21 |
| [03 Default policy → reduced policy](../lab-notebook/03-coverage-cliff.md) | 100/100 → 67/100 | $1.66 → $0.73 | 206 for $1.24 |
| [04 Premium → fan-out, only premium passes](../lab-notebook/04-no-free-lunch.md) | Both 6/6 | $0.24 → $0.24 (0.0%) | 20 for $0.47 |
| [05 Premium → fan-out](../lab-notebook/05-ensemble-fanout.md) | Both 6/6 | $0.25 → $0.13 (−47.0%) | 20 for $0.50 |
| [06 Premium → ordered checks](../lab-notebook/06-fanout-dial.md) | Both 6/6 | $0.25 → $0.13 (−47.0%) | 13 for $0.19 |
| [07 Picking once → default policy](../lab-notebook/07-model-router.md) | 52% → 100% of 100 tasks | $1.59 → $1.66 | 254 for $3.36 |
| [08 Premium → ordered checks on `t-0003`](../lab-notebook/08-arena.md) | Both pass one patch | $0.0820 → $0.0328 | 2 for $0.0395 |

For 01–07 the pass rate is the number of tasks that passed divided by the number of tasks in the run.
The output calls it `coverage`, which is different from [grading coverage](glossary.md#denominators).
Experiment 08 tried [four approaches](head-to-head.md) on a single task, and three of them passed.
With only one task, that can't be read as a 75% pass rate. The times in that comparison are
illustrative.

## Differences between the totals { #accounting }

- In 01 and 03, premium means the last candidate for each task type. The reduced policy in 03 has no
  `deep-reasoner` or `premium-max`, so its own premium baseline is lower, at $1.19. Its 38.9% saving
  is measured against that lower baseline and can't be compared with the 25.5% in 01. The number of
  tasks passed can be compared directly, and the reduced policy passed 33 fewer.
- Experiments 05 and 06 used the same six tasks and selected the same models: `balanced-pro` three
  times, `swift-coder` twice and `deep-reasoner` once. In 05 all the candidates together cost 3.74
  times as much as the selected ones (`0.496812 / 0.132801`), a difference of $0.364011. In 06 no
  task used fan-out, so `fanout.tax_ratio` was reported as `0`. The failed attempts before each pass
  also cost something, and the last column includes them.
- In 07, picking one model up front passed 52 of 100 tasks. The default policy used ordered checks on
  74 tasks and fan-out on 26, and passed all 100. The gap of 48 percentage points is between two
  approaches scored on the same synthetic checks, so it says nothing about any product.

??? example "Models selected on the 100 tasks"
    The table counts how often each model was selected, so each column adds up to 100. It doesn't
    count attempts or passes.

    | Placeholder model | Default policy | Picking once |
    | --- | ---: | ---: |
    | `mini-fast` | 19 | 31 |
    | `swift-coder` | 14 | 23 |
    | `balanced-pro` | 34 | 20 |
    | `deep-reasoner` | 26 | 19 |
    | `premium-max` | 7 | 7 |

    ![Projected cost and pass rate of five approaches on 100 tasks. The cheapest candidate alone passes 22 for $0.19. Trying every candidate passes all 100 for $4.23.](/foundry-cost-aware-model-routing/assets/frontier.svg)

    In the chart, **Cheapest candidate only** uses the cheapest candidate for each task type. The
    default policy counts only the selected models. **Every candidate** (`all_ensemble` in the output)
    counts all the candidates on every task. The $3.36 for all of the default policy's attempts
    isn't on the chart.

??? example "Reproduce a row offline"
    Leave `COST_ROUTER_POLICY` unset so that the bundled policy is used. Six of the rows run a named
    experiment from `experiments/<name>.yaml`. Rows 03 and 08 have commands of their own.

    ```bash
    cost-router hero --json  # 01
    cost-router experiment run curated --json  # 02
    cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth  # 03
    cost-router experiment run limits --json  # 04
    cost-router experiment run ensemble --json  # 05
    cost-router experiment run adaptive --json  # 06
    cost-router experiment run single-call --json  # 07
    cost-router compare --task t-0003 --json  # 08
    ```

    `summary.total_cost_usd` adds up the chosen attempt for each task, even when no candidate passed.
    `summary.fanout` covers only the tasks where all candidates were compared. The last column of the
    table is a separate calculation. We added up `attempts[].signals.cost_usd` from the traces of all
    tasks, whether they were compared or checked in order, and rounded at the end.

    For 01 the traces are in the output of `cost-router replay --synth --json`. For 03 use the shared
    checks from `synthesize_shared_signals()`, because running the reduced policy on its own
    generates new checks in which its last candidate always passes. For 08 add the costs of the two
    models that were tried in order.

The generated checks in 01, 03 and 07 always let the last candidate in the full policy pass, so the
default policy can't score below 100% there. For real models, see the
[Foundry results](routing-measured-results.md), which list the models that answered and how many
tasks each route passed.

## Building it with the Foundry API {#foundry-api}

The [sample on the experiment 08 page](../lab-notebook/08-arena.md#foundry-api) gives you the same kind
of numbers for deployments of real models. It runs one coding task through that experiment's four
approaches and through Model Router, and grades the code in each reply with the task's tests. The
`all calls` column in its output works like the last column of the table above. It adds up every call,
including failures and answers that weren't used.

```bash
# Free, on the stand-in server
python samples/foundry/compare_approaches.py --task toll-schedule

# Makes up to 9 calls to your Azure deployments (billed)
python samples/foundry/compare_approaches.py --task toll-schedule --live
```

```text title="Output from the stand-in server"
approach         passed  all calls      wait  deployments called
cheapest only    no      $0.000216    0.12 s  gpt-5.4-nano
premium only     yes     $0.018442    0.21 s  gpt-5.4
all in parallel  yes     $0.019444    0.21 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
try in order     yes     $0.019444    0.46 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
Model Router     yes     $0.018476    0.21 s  model-router (gpt-5.4-2026-03-05 answered)

In parallel the wait is the slowest call. In order it is the sum of the calls.
The answers, token counts and waits come from the offline stand-in, not from Azure.
```

These numbers come from a small stand-in server on your own machine. We set it up so that `gpt-5.4-nano`
and `gpt-5.4-mini` fail hard tasks such as `toll-schedule`. Trying the models in order therefore takes all
three calls, and the two that fail make it more expensive than calling only `gpt-5.4`. The server makes
up the token counts and waits as well, so this output can't tell you how good the models are.

The full file is
[`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py).
To install it and connect your own deployments, follow [Foundry API sample code](foundry-samples.md).
