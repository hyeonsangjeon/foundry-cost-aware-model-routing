# Measurement protocol

This page explains when the costs of two routes can be compared, using experiment 12 as the
example. Before you quote a saving, make sure that enough answers arrived to grade, that the
cheaper route passed enough tasks and that every reply could be priced. All three have to be true.
A high pass rate doesn't make up for a missing rate.

## Inspect an existing result

The public summary of [experiment 12](../lab-notebook/12-router-modes-measured.md) comes with this
repository. Run the script below from the repository root to read it. It needs no credentials or
private files and makes no Azure calls.

```bash
python - <<'PY'
import json
from pathlib import Path

r = json.loads(Path("docs/assets/03d/published.json").read_text())["result"]
name = "model-router-cost"
g = r["coverage_by_arm"][name]
q = r["quality"]["by_candidate"][name]
print(name, r["backends"][name])
print("graded", g["graded"], "/", g["planned"])
print("tasks", q["tasks_passed"], "/", q["tasks_planned"])
PY
```

```text
model-router-cost {'grok-4-1-fast-reasoning': 68}
graded 68 / 72
tasks 23 / 24
```

We sent these requests to the `model-router-cost` deployment, and every graded reply named
`grok-4-1-fast-reasoning` as the model that answered. The other four requests timed out, so we
can't say which model they went to. `measured: true` in the file refers to the calls we made on
2026-08-06. Reading the file doesn't send them again.

The [older replay command](foundry-live.md) uses the label differently. It prints `recorded` and
`measured: false` because it's describing the replay, which makes no calls. In the offline
experiments, names like `balanced-pro` stand for made-up models. Their projected costs and pass
rates say nothing about Azure Model Router.

## What each percentage counts

Experiment 12 planned 24 Python tasks × four routes × three repeats = 288 results. One task on one
route in one repeat is called a *cell*. A retry is another attempt within the same cell, so it
doesn't add a cell or a task.

| Percentage | How it was calculated in experiment 12 | Field under `result` in the public summary |
| --- | --- | --- |
| Grading coverage | 277 graded / 288 planned = 96.18%. The 11 timeouts (HTTP 408) stay in the denominator. | `grading.coverage` |
| Graded answers that passed | 274 accepted / 277 graded = 98.92%. Answers that never arrived aren't counted. | `coverage.coverage` |
| Task pass rate for Cost | 23 passed / 24 planned = 95.8%. A task needs at least two passes in three attempts, and an attempt with no answer or no grade doesn't count as a pass. | `quality.by_candidate.model-router-cost.pass_rate` |

Look at grading coverage for each route as well as for the whole run. In experiment 12 it was 68/72
for Cost, 69/72 for Balanced, 68/72 for Quality and 72/72 for the direct calls to `gpt-5.6-sol`. A
task can fail without any of its answers being graded. In Cost mode all three attempts at
`toll-schedule` timed out, so there was nothing to grade and the task didn't pass.

## The limits we set before the runs

We set these limits before experiment 11 and repeated them unchanged in the [preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)
for experiment 12. They were chosen for this comparison, and other workloads may need different
ones.

| Check | Rule and what happens if it isn't met |
| --- | --- |
| Enough graded answers | At least 90% of the planned cells are graded on every required route. If a route falls short after retries, or the budget runs out before 90% of the cells are done, the comparison is void. The partial results are kept. |
| Quality | The route passes at least 60% of the tasks and is no more than 10 percentage points below the direct calls. A route that misses either limit can't be used for a savings claim. |
| Same conditions | If the settings that ran differ from the approved ones, the difference has to be reported, and no saving is claimed for a comparison it affects. |
| Complete cost | One reply with no rate rules out a savings claim for that route and for the whole run. The answer itself can be graded as usual. |

Experiments 11, 12 and 13 all used these limits, with three different outcomes.

- [Experiment 11](../lab-notebook/11-router-modes-void.md) is void. The run as a whole reached
  90.6% grading coverage, but only 57 of the 72 Quality results could be graded (79.2%).
  Separately, 125 of the 288 results couldn't be priced.
- In [experiment 12](../lab-notebook/12-router-modes-measured.md) all four routes met the limits.
  Cost passed 23 of 24 tasks and the direct calls passed all 24, a gap of 4.17 percentage points.
  The calculated cost of the run was $3.269553 against a $20 budget.
- In [experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md) all 72 Balanced replies were
  graded, but 12 of them came from `gpt-5.6-terra`, which had no rate. The $1.327674 for Balanced
  and the $4.196595 for the run leave those 12 out, so we can't claim a saving from either.

Repeating 24 prompts three times still gives you only 24 different prompts, so the results can show
a direction and no more (`evidence_tier: directional`).
[Microsoft Learn's evaluation guidance](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload)
(accessed 2026-07-29) treats fewer than 30 prompts as directional and recommends at least 100 for
statistical reliability. The offline demo has 100 tasks, but they're synthetic, so they don't count
as 100 measured prompts.

## How a reply is priced {#61-v1-vs-v2}

The v1 rate cards are for the offline experiments and older examples. They can fill in a `default`
rate when a model isn't listed, and they have no charge for router input. Some of their partner
rates are only illustrative. The `version` field in a v1 card is its revision number. It has nothing
to do with `schema_version: 2`, which marks a v2 card.

A v2 card (`composite-rate-card-v2`) uses the model named in the reply and needs a rate or an alias
for that exact name. For example, `grok-4-1-fast-reasoning` is priced under `grok-4-1-fast`. Each
token count is multiplied by its rate in US dollars per million tokens. In the formula, backend
means the model that answered:

```text
backend = (input − cached) × input rate + cached × cache rate
        + output × output rate + reasoning × reasoning rate
direct  = backend / 1,000,000
routed  = (backend + input × router input rate) / 1,000,000
```

The router charge applies to all router input, including cached tokens. The 2026-08-05 card
(`samples/pricing/foundry-ext-router.yaml`), which we used in experiments 12 and 13, sets it at
$0.14 per million tokens. Some models have a higher rate for long contexts, and the reply doesn't
say which rate applied, so the card uses the higher one. The result is our own calculation and can
differ from the Azure invoice.

Before you use a newer card such as `samples/pricing/foundry-ext-router-2026-08-15.yaml`, check
where its rates come from and when they took effect. Leave the costs of earlier runs as they are.

If a v2 card has no rate for the model or for one of the token types in the reply, the call is
saved with `cost_usd: null` and `pricing.priced: false`, and `pricing.reason` says what was
missing. The run summary then has `cost_complete: false` and `savings_claim_allowed: false`. A call
with no rate still cost something, so leave incomplete totals out of a ranking.

??? note "The two savings percentages in experiment 12"
    Cost was 95.2% cheaper than the direct calls (`1 − 0.064867 / 1.340535`). The public field
    `cost.savings_pct` says 95.8%, because it compares the cheapest route with the most expensive
    one among those whose replies could all be priced. In experiment 12 the most expensive was
    Quality at $1.558659. Say which comparison you mean when you quote either figure. The task pass
    rate for Cost also rounds to 95.8%, but it measures something else.

    Cost per passed task is the cost of a route divided by the tasks it passed. For Cost mode
    that's $0.064867 / 23 = $0.00282. Don't quote it for a route with missing rates or no passed
    tasks.

## Running your own comparison

1. Before you call Azure, write a preregistration and commit it. Say whether you expect the result
   to come out above or below the offline projection, and why. List the tasks, routes, repeats,
   grader, failure rules, denominators, source of the rates, analysis and budget. Then point
   `benchmark.preregistration` at the committed file. Sign in with Microsoft Entra ID instead of a
   key, and get the operator's explicit approval for the exact [run plan](run-plan.md).
2. During the run, use `progress.json` only to decide whether to stop. It shows the share of
   finished cells that returned an answer, which isn't the final grading coverage. Don't change the
   prompts, limits or denominators because of early results.
3. After the run, keep the private run directory and [replay it](ledger.md). Then apply your
   preregistered rules yourself, because the replay doesn't. Share only a summary you've reviewed,
   with credentials, identifiers, raw prompts, answers and private rates removed.

??? note "What the run directory contains and how to trace a missing answer"
    `manifest.json` has the `plan_hash`, `partial`, `stopped_reason` and a `prereg` block with the
    commit, its time, whether the check was bypassed and a note. It also has the SHA-256 hashes of
    four files:

    | File | What's in it |
    | --- | --- |
    | `prereg.md` | A note on the status of the preregistration. The committed preregistration is a separate file. |
    | `traces.jsonl` | One row per attempt, including retries. To trace an answer, follow `task_id`, `repeat_idx`, `candidate_model`, `attempt_idx`, `http_status`, `latency_ms`, `tokens`, `pricing.resolved_model`, `pricing.pricing_key`, `cost_usd`, `pass` and `fail_reason`. |
    | `pricing.snapshot.yaml` | A copy of the rates the run used. A replay calculates with the same ones. |
    | `summary.json` | Totals, failures, grading and results for each route. |

    In a graded run, rows can also have `output_sha256` or `grade_error`. The answers themselves may
    be saved locally in `raw_outputs`, and that directory should never be published. A benchmark
    that uses `exec-signals` needs `harness/grade.py` next to the workload file. Without a grader,
    the answers stay ungraded.

    After an HTTP 429 or 5xx the runner tries again, up to `1 + retry.max_retries` attempts in all.
    It waits 500 ms the first time and doubles the wait up to 30 seconds. In the trace a 429 that
    gets retried is `throttled_429`, a 429 on the last attempt is `throttle_exhausted`, and
    `backoff_ms_total` is the time spent waiting. The runner doesn't retry a 408 or a transport
    failure, because the first request may already have been charged.

??? note "Checking your own limits with measure verify"
    `measure replay` checks that the saved files agree with each other. `measure verify` checks only
    the limits you give it. Neither one applies all the rules on this page. To check a saved run,
    put your limits in the `expect` block of a YAML file and run:

    ```bash
    cost-router measure verify --run 'results/local/run/<run-id>' \
      --contract '<contract.yaml>'
    ```

    | Key under `expect` | What it checks |
    | --- | --- |
    | `min_coverage` | Accepted answers divided by graded answers. This isn't grading coverage or the task pass rate. The check fails if nothing was graded. |
    | `min_savings_pct`, `max_savings_pct` | The range allowed for `cost.savings_pct`. That figure isn't always a comparison with the premium model. |
    | `max_tax_ratio` | The highest route total divided by the lowest, among routes that got a reply. The [offline candidate cost ratio](metrics.md) is a different figure. |
    | `min_escalation_gain` | The difference in coverage between `mix` and `single_call`. The summary has to contain both. |
    | `max_failure_rate` | Failures divided by call attempts. |

    A run more than 90 days old gets a freshness warning, which doesn't fail the check on its own.
    Check the dates of the rates separately.

## Building it with the Foundry API {#foundry-api}

To apply these rules you need a grade and a cost for every reply. The `grade` function checks the
returned code with the grader from the experiments, and it leaves `passed` as `None` when the reply
is empty. `cost_of` prices a reply at the rates of the model that answered. If the card has no rate
for that model, as with `gpt-5.6-terra` in experiment 13, it returns `None`. Don't replace `None`
with `False` or 0. An ungraded answer would then count as a wrong one, and an unpriced call would
add $0 to the total.

```python title="samples/foundry/grade_code.py"
--8<-- "samples/foundry/grade_code.py:grade"
```

```python title="samples/foundry/calculate_cost.py"
--8<-- "samples/foundry/calculate_cost.py:price"
```

```bash
# Free, on the stand-in server
python samples/foundry/grade_code.py --deployment model-router-cost
python samples/foundry/calculate_cost.py --router model-router-cost

# Calls your Azure deployment (billed)
python samples/foundry/grade_code.py --deployment model-router-cost --live
python samples/foundry/calculate_cost.py --router model-router-cost --live
```

```text title="grade_code.py"
answered: grok-4-1-fast-reasoning
passed:   True
detail:   PASS
```

```text title="calculate_cost.py"
answered: grok-4-1-fast-reasoning
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
router:   $0.000023
model:    $0.000379
total:    $0.000402
```

`router` is Model Router's charge on the 166 input tokens, and `model` is the rest of the cost, at
the `grok-4-1-fast` rates. All the rates come from the August 15 card unless you name another one
with `--card`. The answer and the token counts are examples from the stand-in server on your own
machine, so this isn't a real cost.

You can read all of [`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py)
and [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py)
on GitHub. [Foundry API sample code](foundry-samples.md) also has a sample that compares all four
routes.

The [results for 24 tasks on four routes](routing-measured-results.md) come from experiment 12.
[Verify a routing record](ledger.md) shows how to check a saved run.
