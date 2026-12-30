# When can you compare costs?

Check three things before quoting savings: **Did enough answers arrive to
grade? Did the cheaper strategy still pass enough tasks? Could we price
every response?** These are separate tests. A high pass rate cannot make
up for a missing price.

## Inspect an existing result

From the repository root, read the public summary of
[experiment 12](../lab-notebook/12-router-modes-measured.md). No credentials,
Azure calls or private files are needed.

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

`model-router-cost` was the **requested deployment**. Every graded reply
reported **`grok-4-1-fast-reasoning`**. Four requests timed out; do not
assign them a backend. The file's `measured: true` describes calls made
on 2026-08-06. Reading it does not repeat them.

By contrast, the [older adapter](foundry-live.md) labels its replay
`recorded`, `measured: false`. In the offline experiments, names like
`balanced-pro` are synthetic placeholders. Do not attribute their projected
costs or pass rates to Azure Model Router.

## Read the denominator first

The run planned 24 Python tasks × four strategies × three repetitions =
**288 results**. A *cell* is one task, one strategy and one repetition.
A retry adds a call attempt, not a new cell or task.

| Question | Calculation in experiment 12 | Public summary field under `result` |
| --- | --- | --- |
| How much could we grade? | 277 graded / 288 planned = **96.18%**. The 11 HTTP 408 timeouts stay in the denominator. | `grading.coverage` |
| How many graded answers passed? | 274 accepted / 277 graded = **98.92%**. This excludes missing answers. | `coverage.coverage` |
| How many tasks did Cost mode pass? | 23 passed / 24 planned = **95.8%**. A task needs at least two passes in three tries. A missing or ungraded answer has no passing vote. | `quality.by_candidate.model-router-cost.pass_rate` |

Check grading coverage **per strategy**, not just overall. In this run Cost
had 68/72, Balanced 69/72, Quality 68/72 and direct `gpt-5.6-sol` 72/72.
For example, Cost timed out three times on `toll-schedule`. The task did
not pass, even though none of those three answers could be graded.

## Decide whether a comparison qualifies

The [rules registered before experiment 12](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)
set the following limits. They are not universal thresholds for every workload.

| Check | Rule and consequence |
| --- | --- |
| Enough results | At least **90%** of planned cells graded for every required strategy. Falling short after retries, or stopping for budget before 90% completion, invalidates the comparison. Keep the partial evidence. |
| Quality | Pass at least **60% of tasks** and trail direct premium by **no more than 10 percentage points**. A strategy that misses either limit cannot support a savings claim. |
| Comparable conditions | Report any difference between the approved and effective settings. Do not claim savings for a comparison affected by that difference. |
| Complete prices | A single response without a price rules out savings claims for that strategy and the full run. Its answer can still be graded. |

**Three outcomes illustrate the distinction:**

- [Experiment 11](../lab-notebook/11-router-modes-void.md): invalid (VOID).
  Only 57/72 Quality results were graded (79.2%), despite 90.6% overall.
  Separately, 125/288 results lacked a price.
- [Experiment 12](../lab-notebook/12-router-modes-measured.md): all four
  qualified. Cost passed 23/24 versus direct premium's 24/24, a gap of
  4.17 percentage points. The priced total was $3.269553 against a $20 budget.
- [Experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md):
  all 72 Balanced replies were graded, but 12 came from `gpt-5.6-terra`
  without a rate. The $1.327674 for Balanced and $4.196595 for the run
  are **subtotals only**, not evidence of savings.

**How far can you generalize?** Three repetitions of 24 prompts still give
only 24 distinct prompts. The result is directional (`evidence_tier: directional`).
[Microsoft Learn's evaluation guidance](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload)
(accessed 2026-07-29) treats fewer than 30 prompts as directional and
recommends at least 100 for statistical reliability. The 100 synthetic tasks
in the offline demo are not 100 measured prompts.

## Price the reply, not the deployment name {#61-v1-vs-v2}

**v1** tables support the offline and older examples. They can substitute
a `default` price and lack the router input charge. Some partner rates are
illustrative. A table's `version` is not the same as `schema_version: 2`.

**v2** (`composite-rate-card-v2`) uses the returned model and an exact
rate or alias. For example, `grok-4-1-fast-reasoning` maps to the pricing
key `grok-4-1-fast`. Multiply each token count by its USD rate per million:

```text
backend = (input − cached) × input rate + cached × cache rate
        + output × output rate + reasoning × reasoning rate
direct  = backend / 1,000,000
routed  = (backend + input × router input rate) / 1,000,000
```

The markup applies to **all** router input, including cached tokens.
The 2026-08-05 card (`samples/pricing/foundry-ext-router.yaml`) used in
experiments 12 and 13 adds $0.14 per million. Some models use conservative
long-context prices when the tier is unknown. This is not an Azure invoice.
Check the source and effective date before using a newer card such as
`samples/pricing/foundry-ext-router-2026-08-15.yaml`. Do not change old results.

If v2 cannot find the backend's rate or a required component, look for
`cost_usd: null`, `pricing.priced: false` and `pricing.reason`. The run records
`cost_complete: false` and `savings_claim_allowed: false`. **Unknown is not
zero.** Never rank an incomplete subtotal as the cheapest offer.

??? note "Why two different savings percentages appear for experiment 12"
    Cost versus **direct premium** is `1 − 0.064867 / 1.340535` = **95.2%**
    less. The public field `cost.savings_pct` compares the cheapest and
    most expensive fully priced strategies: Cost versus **Quality** at
    $1.558659, or **95.8%** less. Always name the comparator. Neither figure
    is the task pass rate, even though one rounds to the same number.

    Cost per passed task divides a strategy's cost by tasks passed. For
    Cost mode, $0.064867 / 23 = $0.00282. Do not quote a complete cost per
    pass for a strategy missing prices or with no passes.

## Keep the evidence for a new run

1. **Before calling Azure**, commit your expected direction versus the
   offline projection, rationale, task list, strategies, repeats, grader,
   failure rules, denominators, price source, analysis and budget. Pin that
   file in `benchmark.preregistration`. Use keyless Microsoft Entra ID and
   obtain explicit operator approval of the [exact run plan](run-plan.md).
2. **During the run**, use `progress.json` only to decide whether to stop.
   It tracks output received so far, not final grading coverage. Never
   change prompts, thresholds or denominators in response to early results.
3. **Afterward**, keep the private snapshot, [replay it](ledger.md) and
   apply the preregistered rules separately. Share only reviewed summaries
   stripped of credentials, identifiers, raw prompts, responses and private rates.

??? note "Inspect a snapshot or investigate missing answers"
    `manifest.json` records the `plan_hash`, `partial`, `stopped_reason` and
    the `prereg` block (commit, time, bypass status and note). It also records
    SHA-256 fingerprints for four files:

    | File | What to inspect |
    | --- | --- |
    | `prereg.md` | Status note, not the original committed preregistration. |
    | `traces.jsonl` | One row per attempt, including retries. Follow `task_id`, `repeat_idx`, `candidate_model`, `attempt_idx`, `http_status`, `latency_ms`, `tokens`, `pricing.resolved_model`, `pricing.pricing_key`, `cost_usd`, `pass` and `fail_reason`. |
    | `pricing.snapshot.yaml` | Rates fixed for replay. |
    | `summary.json` | Totals, failures, grading and per-strategy results. |

    Graded traces can include `output_sha256` or `grade_error`. Actual
    responses may also be written locally in `raw_outputs`. Never publish
    that directory. A benchmark using `exec-signals` needs a `harness/grade.py`
    beside the workload; without a grader the answer remains ungraded.

    HTTP 429 and 5xx responses allow up to `1 + retry.max_retries` attempts.
    The wait starts at 500 ms, doubling to 30 seconds. Look for
    `throttled_429`, `throttle_exhausted` and `backoff_ms_total`. The runner
    does not retry 408 or transport failures: the original request may
    already have incurred charges.

??? note "Check optional limits with measure verify"
    `measure replay` checks consistency. `measure verify` checks only the
    bounds you supply. Neither command automatically applies all the rules above.
    For a local snapshot and a YAML file with an `expect` block:

    ```bash
    cost-router measure verify --run 'results/local/run/<run-id>' \
      --contract '<contract.yaml>'
    ```

    | Key under `expect` | What the command tests |
    | --- | --- |
    | `min_coverage` | Accepted / graded, not grading coverage or task pass rate. Fails if ungraded. |
    | `min_savings_pct`, `max_savings_pct` | Percentage range for `cost.savings_pct`, not necessarily versus premium. |
    | `max_tax_ratio` | Highest / lowest candidate total among candidates with calls. Not the [offline candidate cost ratio](metrics.md). |
    | `min_escalation_gain` | Difference in coverage between `mix` and `single_call`. Both strategy blocks must exist. |
    | `max_failure_rate` | Failures / call attempts. |

    A snapshot older than 90 days produces a freshness warning, not a
    failure on its own. Check price dates separately.

Next, [compare the recorded results](routing-measured-results.md) or
[verify the saved evidence](ledger.md).
