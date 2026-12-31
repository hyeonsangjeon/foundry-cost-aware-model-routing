---
hide: [toc]
description: The models that answered on four Foundry routes in experiment 12, with cost, tasks passed, grading coverage and timeouts.
---

# Results for 24 tasks on four routes {#routing-mode-measured-results}

In experiment 12, on August 6, 2026, we sent 24 coding tasks through four routes: Model Router's
Cost, Balanced and Quality modes, and direct calls to `gpt-5.6-sol`. The Cost route passed 23 of the
tasks for $0.06, and the direct calls passed all 24 for $1.34. The task that Cost lost had timed out
on all three attempts. The costs are recorded usage multiplied by our rates. The results come from
one run in one Azure AI Foundry tenant, so take them as a rough guide.

Each route had three attempts per task, 72 in all. The table shows the deployment we requested and
the models that answered. A request that timed out has no reply, so we don't know which model was
handling it.

<!-- route-table -->

[Open the measured dashboard :material-arrow-right:](/foundry-cost-aware-model-routing/demo/?view=measured){ .md-button .md-button--primary }
[Download the public data](/foundry-cost-aware-model-routing/assets/03d/published.json){ .md-button download="published.json" }

## Models and cost in each mode {#1-arm-comparison-cost-pass-rate-cost-per-pass}

On the three Model Router routes, the router picked one model for each request and added a markup
for input tokens to that model's own rates. The direct route skipped both. When an answer failed the
checks, we didn't try the task again with a stronger model.

- Cost got all 68 of its replies from `grok-4-1-fast-reasoning`. Its total was 95.2% below the
  direct calls, calculated before rounding.
- Balanced got replies from Grok and two GPT models. In
  [experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md) the same deployment returned a
  different mix of models, and 12 of those replies had no rate. A mode doesn't guarantee which
  models you get.
- Quality, with replies only from GPT models, cost more than the direct calls and passed one task
  fewer.

=== "Cost by route"

    ![Total cost was $0.06 for Cost, $0.31 for Balanced, $1.34 for direct and $1.56 for Quality. Cost was also the cheapest per passed task.](/foundry-cost-aware-model-routing/assets/03d/arm-cost-comparison.en.svg)

=== "Models that answered"

    ![Grok answered on Cost, Grok and two GPT models on Balanced, GPT-5 and GPT-5.5 on Quality, and GPT-5.6-sol on direct.](/foundry-cost-aware-model-routing/assets/03d/backend-distribution.en.svg)

=== "Cost and pass rate"

    ![Each router mode passed 23 of 24 tasks and the direct calls passed all 24. The vertical axis is zoomed in, so the gap looks larger than it is.](/foundry-cost-aware-model-routing/assets/03d/cost-vs-quality-scatter.en.svg)

## Pass rate and grading coverage {#4-11-timeout-cells-we-dont-hide-them}

The pass rate counts tasks, and a task passes when at least two of its three attempts pass. Grading
coverage counts attempts that returned something the grader could check. On the Cost route,
`toll-schedule` timed out three times and `weekday-label` once. Those four missing replies brought
grading coverage down to 68 of 72, but `toll-schedule` was the only task lost, so the route passed
23 of 24. The 4.17 percentage point gap to the direct calls came from timeouts. It isn't evidence
that the code we got back was worse.

Across all four routes we could grade 277 of 288 attempts (96.18%), and 274 of those 277 passed the
checks. That last ratio is `result.coverage` in the public data file. The [glossary](glossary.md)
explains how the three ratios differ.

??? info "Response times, cost per passed task and the 11 timeouts"

    | Route | Median response time | Cost per passed task | Timeouts (HTTP 408) |
    | --- | ---: | ---: | ---: |
    | `router-cost` | 16.2 s | $0.0028 | 4 |
    | `router-balanced` | 12.4 s | $0.0133 | 3 |
    | `router-quality` | 12.0 s | $0.0678 | 4 |
    | `direct-premium` | 4.2 s | $0.0559 | 0 |

    All 11 timeouts were on routed requests: `toll-schedule` (7), `dedupe-stable` (3) and
    `weekday-label` (1). The 90-second read timeout cut them off. The plan also listed an overall
    limit of 120 seconds, but that value was only recorded. There were no HTTP 429 responses. The
    [timeout proposal](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)
    explains why we waited longer in experiment 13.

??? info "The plan, the costs and the public data"

    We [registered the plan](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)
    before the run. It set three limits for every route: at least 90% of attempts graded, at least
    60% of tasks passed, and a pass rate no more than 10 percentage points below the direct calls.
    All four routes met them. The costs add up to $3.27 against a $20 budget, and no rate was
    missing. We calculated them with `composite-rate-card-v2` and haven't checked them against an
    Azure invoice.

    The run is labeled `measured=true`, `evidence_tier=directional` and `partial=false`, and
    replaying the saved record reproduced the summary byte for byte. The table and all three charts
    are drawn from the public data file. It has totals for each route and the timeout details, and
    leaves out the original prompts, the answers and the rates.

    The file's `savings_pct` of 95.8% compares Cost with Quality, while the 95.2% above compares Cost
    with the direct calls. The 95.8% pass rate in the table is a separate figure, 23 of 24 tasks.
    [How to read the results](../honesty.md) lists what each saving is compared with.

The [note on experiment 12](../lab-notebook/12-router-modes-measured.md) covers what we changed
after voiding experiment 11. For the cached tokens in the same logs, see
[Checking prompt caching in the saved logs](prompt-cache-observed.md).
