# 12 Two changes made the cost comparison possible

We gave the models more room to finish their code and set a price for cached
Grok input. We kept the **90% grading threshold** that [experiment 11](11-router-modes-void.md)
missed. This time all four strategies cleared it, and no price was missing.
Cost mode was cheapest, but it lost one task to timeouts.

## Two answers and a timeout

For `weekday-label` we asked `model-router-cost` to replace a chain of `if`
statements with a table mapping numbers to days of the week. Grok returned
working code twice. The third request timed out. **The task still passed**:
we required two passing answers in three tries.

Here’s where the [24 Python tasks](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/tasks.jsonl)
went. Each strategy had **72 attempts**. We count a backend only when a reply
identified it, never by guessing which model was behind a timeout.

| Strategy | Requested deployment | Models in replies across all tasks | Timeouts |
| --- | --- | --- | ---: |
| Cost | `model-router-cost` | `grok-4-1-fast-reasoning` 68 | 4 |
| Balanced | `model-router` | Grok 57, `gpt-5.4` 9, `gpt-5.5` 3 | 3 |
| Quality | `model-router-quality` | `gpt-5` 39, `gpt-5.5` 29 | 4 |
| Direct premium | `gpt-5.6-sol` | `gpt-5.6-sol` 72 | 0 |

## What fixed the two failures?

**A price for cached input.** In experiment 11, 125 Grok replies had cached
tokens but no applicable rate. The August 6 Azure Retail lookup found no separate
Grok cache-discount meter. For this run we set `grok-4-1-fast.cached` to the
ordinary input rate, **$0.20 per million tokens**, not zero. Again, every Cost
reply came from Grok. This time the rate card covered all 125 Grok replies across
Cost and Balanced. The unpriced share fell from **43.4% to 0%**.

**Enough tokens to return code.** We raised `max_output_tokens` from **2,048 to
8,192**. In the first run, 15 Quality responses used the entire allowance on
reasoning. This time every response that arrived could be graded.

| Grading coverage | Experiment 11 (VOID) | Experiment 12 |
| --- | ---: | ---: |
| Quality only | 57/72 (79.2%) | **68/72 (94.4%)** |
| All four strategies | 261/288 (90.6%) | **277/288 (96.18%)** |

We registered both changes together before the new run. We didn’t reprice old
calls or remove timeouts from either denominator.

## What did the lower price buy?

For this workload in one tenant, **Cost mode came in 95.2% below direct premium**:
**$0.064867 versus $1.340535**. That’s recorded usage multiplied by the rates
we fixed before the run, not an Azure invoice. The trade-off was one task.
Each router mode passed **23/24 (95.8%)**; direct premium passed **24/24**.
The 4.17 percentage point gap was within the 10-point limit, and every strategy
cleared the 60% minimum pass rate.

Cost and Balanced lost `toll-schedule`, a function to calculate tolls when
multiple rates overlap. Quality lost `dedupe-stable`, a refactor that removes
duplicates without changing their order. In each case **all three tries timed
out**. The gap tells us about getting an answer in time, not how good the
missing code would have been.

The [full results and charts](../manual/routing-measured-results.md) show all
four prices and the cost per passed task. You can also
[explore the recorded run](/foundry-cost-aware-model-routing/demo/?view=measured)
without sending a request to Azure.

??? note "Prices, comparators and the three denominators"

    - **Prices.** The [v2 rate card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)
      adds $0.14 per million router input tokens to the backend charges.
      Direct calls skip that markup. Grok output and reasoning cost $0.50 per
      million tokens. For `gpt-5.4`, `gpt-5.5` and `gpt-5.6-sol` the card uses
      the higher long-context rates because the response doesn’t identify the
      tier. This can overstate short-prompt costs. The total was **$3.269553**
      against a $20.00 budget.
    - **Order.** `router-cost` ($0.064867), `router-balanced` ($0.305492),
      `direct-premium` ($1.340535), then `router-quality` ($1.558659) matched
      the revised prediction.
      Quality recorded 63,337 reasoning tokens versus 17,170 for direct premium;
      the markup alone doesn’t explain the difference. Per passed task the
      figures were $0.00282, $0.01328, $0.05586 and $0.06777 in that order.
    - **Two comparisons.** The [public bundle](/foundry-cost-aware-model-routing/assets/03d/published.json)
      reports `savings_pct=95.8` for the cheapest versus the most expensive
      complete strategy, **Cost versus Quality**. The 95.2% above uses
      **Cost versus direct premium**, calculated before rounding to cents.
    - **Different counts.** The bundle’s `grading` counts 277 graded attempts
      out of 288 planned. Its `coverage` counts **274 accepted out of 277 graded**.
      Neither is the [task pass rate](../manual/glossary.md), which counts
      24 tasks per strategy. Cost, Balanced, Quality and direct premium had
      grading coverage of 68/72, 69/72, 68/72 and 72/72 respectively.

??? note "Run 03D-2: what stayed fixed and what you can verify"

    The [new preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)
    and fresh approval bound the August 6, 2026 run `20260806T075344Z` to
    `plan_hash sha256:d640dc07…91d2921e`. We kept the same 24 tasks, four
    strategies, three repeats, execution tests, thresholds and budget. All
    288 attempts were recorded (`partial=false`); there were no HTTP 429s.

    Calls used keyless Microsoft Entra ID, in fixed task → repeat → arm order.
    Only `max_output_tokens` came from the plan as a generation setting. The
    API received no seed and the service’s default temperature wasn’t recorded.
    One run on one tenant in one region is directional evidence (`measured=true`,
    `evidence_tier=directional`). The [benchmark notes](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)
    cite a recommendation of at least 100 prompts for a more reliable result.
    Repeating the same 24 tasks doesn’t give us 288 different problems.

    The public bundle includes `result.backends` and `result.failures_detail`.
    The manifest, traces and answers remain local. With those sealed files,
    `cost-router measure replay --run <run-directory>` reproduced the summary
    byte for byte (`cost_mismatches: []`). The later [cache analysis](../manual/prompt-cache-observed.md)
    used no new calls and wasn’t part of this preregistration.

## What if we waited longer?

All eleven HTTP 408s arrived at **90.0–90.7 seconds**, right at the read limit:
seven on `toll-schedule` (including one in Quality), three on `dedupe-stable`
and one on `weekday-label`. The slowest success took 81.8 seconds (Grok), the
99th percentile was 74.8 seconds, and direct premium topped out at 33.5 seconds.

The [timeout proposal](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)
called for doubling the read limit instead of cutting the token allowance again.
It also raised the configured overall value from 120 to 240 seconds, though
the client didn’t enforce a separate overall deadline.
[Experiment 13](13-router-modes-rate-card-gap.md) tried that under a new plan.
