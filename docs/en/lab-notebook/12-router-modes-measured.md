# 12 Comparing cost and pass rate on four routes {#12-cost-and-pass-rate-on-four-routes}

[Experiment 11](11-router-modes-void.md) compared Model Router's Cost, Balanced and Quality modes
with direct calls to `gpt-5.6-sol`. We voided it for two separate reasons: too few Quality answers
could be graded, and Grok's cached input had no rate. On the same day, August 6, 2026, we raised
the output limit, added the missing rate and ran the same 24 tasks again as experiment 12. We kept
the rule that at least 90% of each route's attempts have to be graded. All four routes met it, and
every reply could be priced. Cost was the cheapest route, but it lost one task to timeouts.

## Models and timeouts on each route

One of the tasks, `weekday-label`, asks for a chain of `if` statements to be replaced with a table
that maps numbers to days of the week. On the Cost route, Grok returned working code twice and the
third request timed out. The task passed anyway, because two passing answers out of three are
enough.

We sent all [24 Python tasks](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/tasks.jsonl)
through each route three times, for 72 attempts per route. The table counts a model only when a
reply named it. A request that timed out has no reply, so we can't say which model was working on
it.

| Route | Requested deployment | Models that answered | Timeouts |
| --- | --- | --- | ---: |
| Cost | `model-router-cost` | `grok-4-1-fast-reasoning` 68 | 4 |
| Balanced | `model-router` | Grok 57, `gpt-5.4` 9, `gpt-5.5` 3 | 3 |
| Quality | `model-router-quality` | `gpt-5` 39, `gpt-5.5` 29 | 4 |
| Direct | `gpt-5.6-sol` | `gpt-5.6-sol` 72 | 0 |

## Adding a cached-input rate and raising the output limit {#what-we-changed-after-experiment-11}

The first change was a rate for cached input. In experiment 11, 125 Grok replies had cached tokens
that the rate card didn't cover. On August 6 we searched Azure's retail prices and found no
separate meter for cached Grok input, so we set `grok-4-1-fast.cached` to the ordinary input rate
of $0.20 per million tokens. In experiment 12 Grok again wrote every Cost reply, 68 of them, along
with 57 of the Balanced replies. That happens to add up to 125 as well, and all of them could be
priced. The share of attempts we couldn't price went from 43.4% in experiment 11 to 0% in
experiment 12.

The second change was the output limit. In experiment 11, 15 Quality replies used up the limit on
reasoning and never got to the code. We raised `max_output_tokens` from 2,048 to 8,192, and in
experiment 12 we could grade every reply that arrived.

| Grading coverage | Experiment 11 (void) | Experiment 12 |
| --- | ---: | ---: |
| Quality only | 57/72 (79.2%) | 68/72 (94.4%) |
| All four routes | 261/288 (90.6%) | 277/288 (96.18%) |

We registered both changes before running experiment 12. We didn't go back and reprice the calls
from experiment 11, and timeouts stay in the denominator in both columns.

## Comparing cost and pass rate with direct calls {#cost-fell-and-one-task-was-lost}

On these 24 tasks the Cost route came to $0.064867. Calling `gpt-5.6-sol` directly came to
$1.340535, so Cost was 95.2% cheaper. Both figures are recorded usage from one tenant multiplied by
the rates we fixed before the run, and we haven't checked them against an Azure invoice. The cost of
Grok's replies is slightly too low, because
[the tokens in its answers are missing from our records](09-live-routing-proof.md#zero-output-tokens-and-a-missing-router-charge).

Each of the three router modes passed 23 of the 24 tasks (95.8%), and the direct calls passed all
24. The gap of 4.17 percentage points is within the 10-point limit we had set, and every route
cleared the 60% minimum pass rate.

Cost and Balanced lost `toll-schedule`, which asks for a function that totals tolls when several
rates overlap. Quality lost `dedupe-stable`, a refactor of a function that removes duplicates and
keeps the original order. In each case all three attempts timed out and there was no code to grade.
The gap comes from answers that didn't arrive in time, so it says nothing about how good that code
would have been.

The costs for all four routes and the cost per passed task are in the
[full results and charts](../manual/routing-measured-results.md). You can also
[browse the recorded run](/foundry-cost-aware-model-routing/demo/?view=measured) without sending a
request to Azure.

??? note "How the costs, savings and pass rates are calculated"

    - For the three router modes, the [v2 rate card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)
      adds a markup of $0.14 per million input tokens to the rates of the model that answered. Direct
      calls don't pay it. Grok's output and reasoning tokens cost $0.50 per million. `gpt-5.4`,
      `gpt-5.5` and `gpt-5.6-sol` have a higher rate for long context, and the reply doesn't say which
      rate applied, so the card uses the higher one. That can overstate what a short prompt costs. The
      four routes together came to $3.269553 against a $20.00 budget.
    - We can't tell how many of Grok's answer tokens are missing. If its answers were about as long as
      those from `gpt-5.6-sol`, Cost and Balanced would each cost about $0.004 more. That would put Cost
      at about $0.069, which is 94.8% below the direct calls instead of 95.2%.
    - From lowest to highest, the costs were `router-cost` ($0.064867), `router-balanced` ($0.305492),
      `direct-premium` ($1.340535) and `router-quality` ($1.558659). That matches our prediction, which
      we had revised after experiment 11. Per passed task, in the same order, they were $0.00282,
      $0.01328, $0.05586 and $0.06777. Quality logged 63,337 reasoning tokens and the direct calls
      17,170, so the markup alone doesn't explain why Quality cost more.
    - The 95.2% above compares Cost with the direct calls, using the costs before rounding to cents.
      The [public data file](/foundry-cost-aware-model-routing/assets/03d/published.json) reports
      `savings_pct=95.8`, which compares the cheapest and the most expensive of the fully priced
      routes, Cost and Quality. The 95.8% pass rate (23 of 24 tasks) is a different figure that rounds
      to the same number.
    - In the same file, `grading` counts the attempts we could grade, 277 of the 288 planned, and
      `coverage` counts the graded answers that passed, 274 of 277. The
      [task pass rate](../manual/glossary.md) uses a third denominator, the 24 tasks on each route.
      Grading coverage was 68/72 for Cost, 69/72 for Balanced, 68/72 for Quality and 72/72 for the
      direct calls.

??? note "What stayed the same, and how we verified experiment 12 (run 03D-2)"

    The changed settings needed a [new preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)
    and a new approval, which tied the August 6, 2026 run `20260806T075344Z` to
    `plan_hash sha256:d640dc07…91d2921e`. The 24 tasks, four routes, three repeats, tests, thresholds
    and budget were the same as in experiment 11. All 288 attempts are in the record
    (`partial=false`), and there were no HTTP 429s.

    Calls used keyless Microsoft Entra ID and went in a fixed order: task, then repeat, then route.
    The only generation setting taken from the plan was `max_output_tokens`. The client doesn't send
    a seed, and temperature stayed at the service default, which wasn't recorded. This is one run in
    one tenant and one region (`measured=true`, `evidence_tier=directional`). The
    [benchmark notes](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)
    cite a recommendation of at least 100 prompts for a more reliable result, and repeating the same
    24 tasks doesn't turn them into 288 different problems.

    In the public data file, `result.backends` lists the models that answered and
    `result.failures_detail` lists the timeouts. The manifest, traces and answers stay on the local
    machine. With those files, `cost-router measure replay --run <run-directory>` reproduced the
    summary byte for byte (`cost_mismatches: []`). After the run we also reread the logs to
    [look at prompt caching](../manual/prompt-cache-observed.md). That took no new calls and wasn't
    part of this preregistration.

## Checking the 11 timeouts {#all-11-timeouts-came-at-the-90-second-limit}

The 11 timeouts (HTTP 408) ended after 90.0 to 90.7 seconds, because 90 seconds was as long as the
client waited to read a response. Seven were on `toll-schedule` (one of those on Quality), three on
`dedupe-stable` and one on `weekday-label`. Among the replies that did arrive, the slowest took 81.8
seconds, from Grok, and the 99th percentile was 74.8 seconds. No direct call took longer than 33.5
seconds.

After the run we wrote a [timeout proposal](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md).
It suggested doubling the read limit rather than lowering the output limit again, which would have
brought back the empty answers from experiment 11. It also proposed raising the overall limit in the
settings from 120 to 240 seconds, although that value is only recorded and never stops a call.

## Building it with the Foundry API {#foundry-api}

This sample makes the same comparison as experiment 12 on as many of the 24 tasks as you choose. For
each task it calls the four deployments below in turn and runs the task's tests on the code each one
returns. At the end it prints a table of passes and costs.

```python title="samples/foundry/compare_routes.py"
--8<-- "samples/foundry/compare_routes.py:routes"
```

??? example "The code that sends the requests and grades the replies"
    ```python title="samples/foundry/compare_routes.py"
    --8<-- "samples/foundry/compare_routes.py:loop"
    ```

```bash
# Free, on the stand-in server (two tasks, three times each)
python samples/foundry/compare_routes.py --tasks 2 --repeats 3

# Makes 24 calls to your Azure deployments (billed)
python samples/foundry/compare_routes.py --tasks 2 --repeats 3 --live
```

```text title="Output from the stand-in server"
route            tasks passed  graded  cost       models that answered
router-cost      2/2           6/6     $0.002396  grok-4-1-fast-reasoning 6
router-balanced  2/2           6/6     $0.002396  grok-4-1-fast-reasoning 6
router-quality   2/2           6/6     $0.118838  gpt-5-2025-08-07 3, gpt-5.5-2026-04-24 3
direct-premium   2/2           6/6     $0.195720  gpt-5.6-sol 6

The answers and token counts come from the offline stand-in, not from Azure.
```

This table isn't a result from experiment 12. The stand-in server on your own machine uses the names of
the models that answered in that run, but its answers and token counts are made up, so these costs and
passes say nothing about the routes.

With `--tasks 24 --repeats 3` the sample makes 288 attempts, as many as experiment 12, but waits up to
180 seconds for each reply instead of 90. It has no budget and doesn't save the calls. If you want to pay
for a full comparison, copy
[`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml)
instead. It's a [run plan](../manual/run-plan.md) with the same four routes and a budget, and you approve
it before the first paid call. The rest of this sample is in
[`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py),
and the other samples are in [Foundry API sample code](../manual/foundry-samples.md).

[Experiment 13](13-router-modes-rate-card-gap.md) ran with the longer time limits from the timeout
proposal, under a new plan.
