# Offline results

On 100 synthetic tasks, the default policy passed all 100. Counting **only the
selected model** per task gave **$1.66**, 25.5% below the $2.23 premium baseline.
Counting **all 254 attempts** instead gave **$3.36**. The choice of what to count
reverses the cost comparison.

## Experiments 01–08 { #results }

These are repeatable projections with placeholder models and example rates
(`measured=false`). Each row links to its source. The last column counts every
attempt for the **right-hand strategy**, including failures and discarded results.
It replaces the selected cost; don't add the two. Percentages use unrounded totals.

| Comparison | Projected passes | Reported cost, USD | All attempts, USD |
| --- | --- | --- | --- |
| [01 Premium → default policy](../lab-notebook/01-hero.md) | Both 100/100 | $2.23 → **$1.66** (−25.5%) | 254 for $3.36 |
| [02 Premium → curated routing](../lab-notebook/02-curated.md) | Both 5/5 | $0.13 → **$0.06** (−56.7%) | 11 for $0.21 |
| [03 Default → reduced policy](../lab-notebook/03-coverage-cliff.md) | 100/100 → **67/100** | $1.66 → $0.73 | 206 for $1.24 |
| [04 Premium → fan-out, only premium passes](../lab-notebook/04-no-free-lunch.md) | Both 6/6 | $0.24 → $0.24 (0.0%) | 20 for $0.47 |
| [05 Premium → fan-out](../lab-notebook/05-ensemble-fanout.md) | Both 6/6 | $0.25 → $0.13 (−47.0%) | 20 for **$0.50** |
| [06 Premium → ordered checks](../lab-notebook/06-fanout-dial.md) | Both 6/6 | $0.25 → $0.13 (−47.0%) | 13 for **$0.19** |
| [07 Generic single call → default policy](../lab-notebook/07-model-router.md) | **52% → 100%** of 100 | $1.59 → $1.66 | 254 for $3.36 |
| [08 Premium → ordered checks on `t-0003`](../lab-notebook/08-arena.md) | Both pass one patch | $0.0820 → $0.0328 | 2 for $0.0395 |

**Pass rate** in 01–07 is accepted tasks divided by counted tasks (`coverage`),
not [grading coverage](glossary.md#denominators). In 08, three of
[four routes](head-to-head.md) pass **one** task. That isn't a 75% task pass rate.
The time estimates in that comparison are illustrative.

## Why the totals differ { #accounting }

- **01 and 03:** Premium means the last candidate **for that class**. Removing
  `deep-reasoner` and `premium-max` also lowers the reduced policy's own premium
  baseline to $1.19. Its 38.9% saving and the original 25.5% use different
  denominators. Compare the task counts first: 33 fewer pass.
- **05 and 06:** The same six tasks select `balanced-pro` three times,
  `swift-coder` twice and `deep-reasoner` once. In 05, all candidates cost **3.74×**
  the selected candidates (`0.496812 / 0.132801`); the **difference** is $0.364011.
  In 06, no task fans out, so `fanout.tax_ratio` returns `0` by convention.
  Ordered retries still cost something in the all-attempt calculation.
- **07:** A generic up-front pick passes 52 of 100. The default policy uses
  ordered checks on 74 tasks and fan-out on 26. Its **+48 percentage points**
  compare two strategies on identical synthetic checks, not two products.

??? example "Which models were selected on the 100 tasks?"
    These are selections, not attempts or passes. Each column totals 100.

    | Alias | Default policy | Generic single call |
    | --- | ---: | ---: |
    | `mini-fast` | 19 | 31 |
    | `swift-coder` | 14 | 23 |
    | `balanced-pro` | 34 | 20 |
    | `deep-reasoner` | 26 | 19 |
    | `premium-max` | 7 | 7 |

    ![Five projected strategies on 100 tasks. Cheapest-only passes 22 for $0.19. Trying every candidate passes all 100 for $4.23.](/foundry-cost-aware-model-routing/assets/frontier.svg)

    In the chart, “all-mini” uses the cheapest model **in each class**. The
    default policy counts selected models only, while `all_ensemble` counts
    every candidate on every task. The chart doesn't show the $3.36 sum of the
    default policy's attempts.

??? example "Reproduce a row without sending a prompt"
    Use the bundled policy, with `COST_ROUTER_POLICY` unset. The six named runs
    read `experiments/<name>.yaml`. Rows 03 and 08 use separate commands.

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

    `summary.total_cost_usd` sums the chosen attempt per task, even when no
    candidate passes. `summary.fanout` covers **compare-mode tasks only**.
    The final column is a separate calculation from the underlying traces:
    sum `attempts[].signals.cost_usd` across both modes before rounding.
    For 01, inspect `cost-router replay --synth --json`. For 03, use the shared
    checks from `synthesize_shared_signals()`, not a new run of the reduced policy
    alone. In 08, add the two attempted models' costs for the ordered route.

The synthetic generator guarantees a passing last candidate in the full policy.
To see which backends actually answered and how often their outputs passed,
use the [measured results](routing-measured-results.md) instead.
