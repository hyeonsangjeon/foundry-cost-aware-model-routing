# 03 Removing two models cost us 33 passes

We took `deep-reasoner` and `premium-max` out of the routing policy and repeated the 100 tasks from [01](01-hero.md).
Selected costs fell from **$1.66 to $0.73**, but the pass rate fell from **100% to 67%**.
The cheaper policy left a third of the work unfinished.

These are synthetic model aliases. Both policies used the same generated checks and example prices offline, with no live calls (`measured=false`).

## Where did the 33 failures come from?

On review task `t-0010`, `mini-fast` and `balanced-pro` both failed lint. The original policy could still pick `deep-reasoner`, which passed. The [shorter policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml) ran out of candidates.

| Task type | Candidates left, in order | Removed | New failures |
| --- | --- | --- | ---: |
| Plan (`plan`) | `swift-coder` → `balanced-pro` | `deep-reasoner` | 12 of 15 |
| Review (`validate`) | `mini-fast` → `balanced-pro` | `deep-reasoner` | 8 of 18 |
| Patch a repo (`repo_patch`) | `swift-coder` → `balanced-pro` | `deep-reasoner`, `premium-max` | 13 of 17 |
| Write code or tests (`generate`, `test`) | `mini-fast` → `swift-coder` → `balanced-pro` | None | 0 of 50 |

The original policy passed 26 of those tasks with `deep-reasoner` and 7 with `premium-max`.
The new policy still offered at least two models per task, but none of them could pass those 33.

!!! warning "Why 38.9% doesn't beat 25.5%"
    The CLI compares each policy with **its own** most expensive choices. Removing candidates lowers that
    baseline from **$2.23 to $1.19**. The percentages have different starting points, and the new policy
    misses the original pass rate by **33 percentage points**.

??? info "Why the two policies must share checks"
    With `--synth`, the regression command generates results once for the combined candidate list.
    The most expensive candidate for each type of task is guaranteed to pass. The shorter list doesn't get
    a new guaranteed pass. Running the policies separately with freshly generated checks would hide the problem.

    The exact selected totals are $1.659167 and $0.727969. A failed task still contributes the cost of
    the selected attempt. A model name in `chosen` alone doesn't mean the checks passed.
    [Counting all 206 attempts](../manual/projection-results.md#results) under the reduced policy gives $1.238727.

## Reproduce offline

```bash
cost-router policy validate --policy experiments/policies/cost-cut.yaml
cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth
```

The file is valid. The second command **reports** the regression rather than failing a threshold check. Look for `signals=shared-synth` and `coverage: 67.0%` against 100% in the original policy. Here `coverage` is the [task pass rate](../manual/glossary.md).

[Next: keep the expensive models, but make every task need one.](04-no-free-lunch.md)
