---
hide: [toc]
description: Which models served each Foundry route in experiment 12? Compare actual replies, costs, tasks passed, grading coverage and timeouts.
---

# Four routes through the same 24 tasks {#routing-mode-measured-results}

**Cost passed 23 tasks for $0.06. Direct GPT passed 24 for $1.34.** The gap was
one task lost to timeouts. These are usage-based costs from experiment 12, a single
Azure AI Foundry run in one tenant on August 6, 2026. The result is directional, not a price quote.

Each route got three tries per task, **72 planned attempts**. Compare the deployment
we requested with the models that answered. We don't know the model for a timeout.

<!-- route-table -->

[Open the measured dashboard :material-arrow-right:](/foundry-cost-aware-model-routing/demo/?view=measured){ .md-button .md-button--primary }
[Download the public data](/foundry-cost-aware-model-routing/assets/03d/published.json){ .md-button download="published.json" }

## What changed with the mode? {#1-arm-comparison-cost-pass-rate-cost-per-pass}

The three Model Router deployments chose one backend per request. The direct route
skipped that step. There was no retry with a stronger model after a failed grade.

- **Cost** returned only `grok-4-1-fast-reasoning` in the 68 responses we could identify.
  It cost **95.2% less than direct** using unrounded totals. The same mode need not pick the same models tomorrow.
- **Balanced** mixed Grok and two GPT models. In [experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md) the same deployment returned a different mix and 12 calls had no price.
- **Quality** returned only GPT models. It cost more than going direct without passing more tasks.
  Routed prices include an input markup in addition to the backend rate.

=== "Cost by route"

    ![Cost $0.06, Balanced $0.31, direct $1.34, Quality $1.56. Cost per passed task was lowest for Cost.](/foundry-cost-aware-model-routing/assets/03d/arm-cost-comparison.en.svg)

=== "Model mix"

    ![Cost returned Grok, Balanced mixed Grok and GPT, Quality returned GPT-5 and GPT-5.5, direct returned GPT-5.6-sol.](/foundry-cost-aware-model-routing/assets/03d/backend-distribution.en.svg)

=== "Cost vs pass rate"

    ![All router modes passed 23 of 24 tasks; direct passed all 24. The vertical scale is zoomed in.](/foundry-cost-aware-model-routing/assets/03d/cost-vs-quality-scatter.en.svg)

## Why 23 of 24 is not 68 of 72 {#4-11-timeout-cells-we-dont-hide-them}

**Task pass rate** needs two successful repeats out of three. **Grading coverage**
counts how many attempts produced something the grader could evaluate.
For Cost, `toll-schedule` timed out three times and `weekday-label` once. That lost
four replies, but only one task. The **4.17 percentage point** pass-rate gap is not
evidence that the returned code was worse.

Across all four routes, **277/288** attempts were graded (96.18%).
Of those, **274/277** passed the checks (`result.coverage`). That's a third
denominator. [See the glossary](glossary.md).

??? info "Timing, cost per pass and the 11 timeouts"

    | Strategy | Median reply | Cost per passed task | HTTP 408 |
    | --- | ---: | ---: | ---: |
    | `router-cost` | 16.2 s | $0.0028 | 4 |
    | `router-balanced` | 12.4 s | $0.0133 | 3 |
    | `router-quality` | 12.0 s | $0.0678 | 4 |
    | `direct-premium` | 4.2 s | $0.0559 | 0 |

    All 11 timeouts hit routed requests: `toll-schedule` (7), `dedupe-stable` (3)
    and `weekday-label` (1). The read timeout was 90 seconds. The plan also
    recorded 120 seconds overall, not an enforced deadline.
    There were no HTTP 429 responses. [Why we changed the timeout](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md).

??? info "Source, eligibility and accounting"

    The [registered plan](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d2-router-modes.md)
    predates the run. All four routes cleared the 90% grading floor, 60% task pass
    floor and maximum 10 percentage point drop from direct. Priced total:
    **$3.27 against a $20 cap**. No rate was missing. The recorded usage was priced
    with `composite-rate-card-v2`, not reconciled against an invoice.

    `measured=true`, `evidence_tier=directional`, `partial=false`. The sealed record
    reproduced the summary byte for byte. The public extract contains aggregates
    and timeout metadata, not the original prompts, answers or private rates.
    It powers this table and all three charts.

    The bundle's `savings_pct` of **95.8%** compares Cost to **Quality**, not direct.
    [Check the denominators before citing a result](../honesty.md).

Read [what changed after the void run](../lab-notebook/12-router-modes-measured.md)
or [what the cached tokens revealed](prompt-cache-observed.md).
