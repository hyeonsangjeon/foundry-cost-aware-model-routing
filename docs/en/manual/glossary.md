# Glossary

In experiment 12, `router-cost` had a **95.8% pass rate** and **94.4% grading
coverage**. Both are correct. The first counts tasks solved; the second counts
responses that could be graded.

## What is the denominator? { #denominators }

An **arm** is one strategy tested on the same tasks under the same plan.
A **cell** is one task, one arm and one repeat. Experiments 11–13 each planned
24 tasks × 4 arms × 3 repeats = **288 cells**, or **72 per arm**. A retry adds
another **attempt**, not another planned cell.

| Metric | Numerator / denominator | Example |
| --- | --- | --- |
| Offline pass rate (`coverage`) | Accepted tasks / tasks counted | 03, reduced policy: 67/100 = **67%** |
| Measured pass rate (`pass_rate`) | Tasks passing a majority of repeats / tasks planned for the arm | 12, `router-cost`: 23/24 = **95.8%** |
| Grading coverage | Cells with a pass or fail verdict / planned cells | 12, `router-cost`: 68/72 = **94.4%**; overall: 277/288 = **96.18%** |
| Accepted among graded cells | Passing cells / graded cells | 12, overall: 274/277 = **98.917%** |

**Two passes and one timeout** still solve a task: two passes out of three
are a majority. Grading coverage for that task is 2/3, and acceptance among
graded cells is 2/2. A graded failure counts toward grading coverage; a missing
verdict does not.

??? info "Which JSON field does a threshold check?"
    In the [experiment 12 data](/foundry-cost-aware-model-routing/assets/03d/published.json),
    keys under `by_candidate` and `coverage_by_arm` are deployment names.

    | Field | Interpretation |
    | --- | --- |
    | `result.quality.by_candidate.<deployment>.pass_rate` | Task pass rate for the arm |
    | `result.coverage_by_arm.<deployment>.coverage` | Grading coverage for the arm; the 90% floor applies to **each arm** |
    | `result.grading.coverage` | Grading coverage across the run |
    | `result.coverage.coverage` | Accepted among graded cells; `measure verify` checks this for `min_coverage` |

    In offline experiment YAML, `expect.min_coverage` checks the **task pass rate**
    instead. It says nothing about grading completeness.

## Arm, deployment or backend? { #experiment-arm-labels }

The **arm** names the strategy. The **deployment** is what the client requests.
The **backend** is the model that answers, identified by `response.model`.
For example, in experiment 12 all 68 graded responses for `router-cost` came
from `grok-4-1-fast-reasoning`.

| Arm in 11–13 | Request | Deployment |
| --- | --- | --- |
| `router-cost` | Model Router in Cost mode | `model-router-cost` |
| `router-balanced` | Model Router in Balanced mode | `model-router` |
| `router-quality` | Model Router in Quality mode | `model-router-quality` |
| `direct-premium` | Direct call, no router | `gpt-5.6-sol` |

**Offline names are separate.** The baselines `cost`, `balanced` and `quality`
pick the first, middle and last candidates in a [task's policy](experiment-atlas.md#candidates).
With four candidates, `balanced` takes the third: `deep-reasoner` for a patch,
not `balanced-pro`. The `all_premium` baseline takes the last candidate for
each class, not `direct-premium`.

## Which cost is this? { #costs }

| Term | What counts |
| --- | --- |
| Single call | Pick one candidate before seeing checks. The generic `single_call` strategy uses task value to pick a tier. |
| Ordered checks | Try candidates in order and stop at the first pass. Earlier failed attempts still happened in the simulation. |
| Fan-out | Evaluate all candidates for the task in parallel. `fanout.tax_ratio` divides their combined cost by the selected cost **on fan-out tasks only**. |
| Selected cost vs all attempts | Offline `total_cost_usd` counts one choice per task. The [all-attempt sum](projection-results.md#accounting) includes every candidate evaluated, even on ordered routes. |
| Cost per pass | Known priced cost for an arm / tasks passed by that arm, not the number of passing replies. |
| Composite pricing | The [v2 rate card](measurement-protocol.md#61-v1-vs-v2) adds a router input-token charge to the serving backend's rates. A direct call has no router charge. |
| Cost-complete | `cost_complete=true` means no recorded call cost was withheld. If a rate is missing, **fail-closed** means `cost_usd=null`, not zero. That arm cannot support a savings claim. |

**Percentage points (pp)** measure a gap between rates: 24/24 and 23/24
differ by 4.17 pp. **Savings** divide the cost difference by the comparator's
cost before rounding. In [experiment 12](routing-measured-results.md), `router-cost`
saved **95.2%** against `direct-premium` but **95.8%** against `router-quality`.
Against `router-quality` it saved **94.7%** in [experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md).

??? note "Evidence and configuration labels"
    - **`measured=false` / `measured=true`:** 01–08 use synthetic data. An original
      measured run records real calls and usage, not an invoice or a guarantee of
      graded answers. `provenance` distinguishes `live` calls, `recorded` captures
      and `test` clients. Playing a recording makes no new measurement.
    - **`evidence_tier=directional`:** Results describe one small workload and
      environment. The five tasks in 09–10 and the 24 in 11–13 do not establish
      population-wide performance. `03D` is the file label for 11–13.
    - **[Fleet](fleet.md):** The deployment catalog and assignments to arms.
    - **[`plan_hash`](run-plan.md):** Fingerprint of the resolved execution plan,
      including the workload and rates.
    - **[Audit ledger](ledger.md):** An append-only, hash-linked record for checking
      decisions and recalculating costs.

Before quoting a result, check [what the evidence supports](../honesty.md):
name the run, the comparator and the denominator.
