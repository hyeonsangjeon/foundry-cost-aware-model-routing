# Policies by task

`mini-fast` ranks first for writing tests but isn't eligible for repository
patches. The patch list starts with `swift-coder` and is the only one to include
`premium-max`. These are **synthetic aliases**, not deployments (01–08, `measured=false`).

## Which models are eligible? { #candidates }

Read each row left to right. The [seed policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml)
sets the order. **Bold** marks the model selected for that particular
[curated example](../lab-notebook/02-curated.md), not a permanent assignment.

| Task class | Candidate order | Example |
| --- | --- | --- |
| `plan` | `swift-coder` → **`balanced-pro`** → `deep-reasoner` | `t-0004` Plan cursor pagination |
| `generate` | **`mini-fast`** → `swift-coder` → `balanced-pro` | `t-0001` Write `slugify` |
| `test` | `mini-fast` → `swift-coder` → **`balanced-pro`** | `t-0006` Test `merge_intervals` |
| `validate` | **`mini-fast`** → `balanced-pro` → `deep-reasoner` | `t-0005` Review retry logic |
| `repo_patch` | `swift-coder` → **`balanced-pro`** → `deep-reasoner` → `premium-max` | `t-0003` Fix `parse_duration` |

The **premium-on-every-task baseline** picks the last candidate in each row.
For tests that's `balanced-pro`; for planning it's `deep-reasoner`. No task uses all five.

??? info "How to read the policy values"
    Use the diagram as a key to the five names, not a route or a price list.
    The table below gives the actual settings for each class.

    ![The five placeholder tiers, from lightweight mini-fast to premium-max](/foundry-cost-aware-model-routing/assets/models-ladder.svg)

    Each pair below is `prior_pass` / `prior_usd_resolved`, in the same order as the table.
    The first helps generate synthetic checks. The second ranks candidates by assumed
    dollars per resolved task. Neither is a measured pass rate or the price of a call.

    | Class | First | Second | Third | Fourth |
    | --- | --- | --- | --- | --- |
    | `plan` | 0.55 / 0.40 | 0.72 / 1.10 | 0.86 / 2.80 | — |
    | `generate` | 0.74 / 0.12 | 0.80 / 0.35 | 0.88 / 1.05 | — |
    | `test` | 0.68 / 0.15 | 0.79 / 0.38 | 0.86 / 1.00 | — |
    | `validate` | 0.71 / 0.14 | 0.85 / 0.95 | 0.90 / 2.50 | — |
    | `repo_patch` | 0.48 / 0.55 | 0.66 / 1.40 | 0.79 / 3.10 | 0.82 / 5.20 |

## When does the router check every candidate? { #selection }

Before looking at results, the budget rule checks two settings. If task value
is at least `budget.compare_min_value` (default `0.75`) **and** the class has
at least `budget.min_compare_candidates` (default `2`), it uses **compare**.
Otherwise it checks candidates **in order**.

Compare the paths for `t-0003` in experiments 05 and 06. They use the same
checks: the patch must apply, compile, pass tests and pass lint. In this file,
`swift-coder` fails only the tests.

=== "Compare all candidates"

    With the default threshold, `ensemble.yaml` evaluates the whole row in parallel.
    `compare_select()` picks the highest fraction of passing checks. Policy order
    breaks the three-way tie.

    ```text
    t-0003 ┬─ swift-coder    3/4
           ├─ balanced-pro   4/4  ← chosen
           ├─ deep-reasoner  4/4
           └─ premium-max    4/4
    ```

=== "Check in order"

    `adaptive.yaml` raises the threshold to `1.1`, above every task value.
    `ordered_select()` moves on only after a failed check and stops at the first pass.

    ```text
    t-0003 → swift-coder  3/4 → balanced-pro  4/4  ← stop
    ```

In both modes the trace names a `chosen` model. If none passes, the best-scoring
attempt still appears there, but its `accepted` flag is false. The offline total
counts the chosen model's cost, not the sum of `attempts`.

??? note "Where do the class and task value come from?"
    `src/router/classify.py` uses `class` or `task_class` first. If absent, a diff
    of at least 40 lines indicates `repo_patch`. Otherwise it checks keywords for
    patching, tests, validation and planning, then defaults to `generate`.

    `src/router/budget.py` uses an explicit numeric `value` if supplied. Otherwise
    it starts at 0.25 (easy), 0.55 (medium), 0.85 (hard) or 0.40 (unknown).
    Add 0.05 for 100–399 changed lines or 0.15 for 400 or more, and 0.05 for an
    explicit `repo_patch`. Values stay between 0 and 1. For `t-0003`, a medium
    patch of 428 lines, that gives **0.55 + 0.15 + 0.05 = 0.75**.

### What if we choose just once? { #model-router-one-pick-vs-observe-and-escalate }

`single_call` is a separate comparison strategy, not a third budget setting.
`single_call_pick()` in `src/router/baseline.py` multiplies task value by the
number of candidates, rounds down and caps the zero-based index at the last slot.
For `t-0003`, `0.75 × 4 = 3` selects `premium-max` before any checks. No retry follows.

## Which file changes the route? { #configuration }

The [experiment YAML files](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/experiments)
share `samples/telemetry/mixed-coding-workload.sample.jsonl`. With `dataset.synth: true`,
the generator creates checks for all 100 tasks and guarantees the last candidate
passes. With `false`, only task IDs in `dataset.signals` participate.

| File in `experiments/` | Check source in `samples/responses/` or switch | Ordered / compare |
| --- | --- | ---: |
| `hero.yaml`, `single-call.yaml` | `synth: true` | 74 / 26 |
| `curated.yaml` | `routing-signals.sample.json` | 4 / 1 |
| `limits.yaml` | `hard-tasks-signals.sample.json` | 0 / 6 |
| `ensemble.yaml` | `ensemble-fanout-signals.sample.json` | 0 / 6 |
| `adaptive.yaml` | Same as `ensemble.yaml`, threshold `1.1` | 6 / 0 |

These counts describe the routed strategy, not the single pick. In `limits.yaml`,
only the last candidate passes; all six tasks still use **compare**, not sequential retries.

- **Policy:** The router uses `policy` if set, then `COST_ROUTER_POLICY`,
  then the seed file.
  The [reduced policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)
  removes `deep-reasoner` from planning, validation and patches, and `premium-max` from patches.
  `policy regression --synth` generates shared checks from both policies together, so
  deleting a fallback doesn't make the new last candidate pass automatically.
- **Prices:** `pricing` defaults to `samples/pricing/illustrative.yaml`. The replay
  recalculates cost from token counts and example rates, not the fixture's `cost_usd`.
- **Run checks:** [`expect` settings](experiments.md) test outcomes without changing
  the route. For example, `max_delta_pct: 0.0` rules out savings in `limits.yaml`;
  `min_escalation_gain: 0.30` requires a gain of 30 percentage points in `single-call.yaml`.

??? note "Where do actual model names come from?"
    The aliases above have no one-to-one mapping to a deployed model. In
    [experiment 09](../lab-notebook/09-live-routing-proof.md), one `model-router`
    deployment returned `gpt-5.4-2026-03-05` three times and `grok-4-1-fast-reasoning`
    twice in `response.model`. Those were observed selections (`measured=true`),
    not a test of the seed policy. The historical costs omit the router input markup.

    ![A single deployment authenticates through Entra and returns the selected backend in response.model](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)

## Inspect a decision

```bash
cost-router policy show
cost-router route-once --task-id t-0006
cost-router route-once --task-id t-0003
```

Compare `mode`, `attempts` and `chosen`. Both tasks select `balanced-pro`, but
only the second checks every candidate in parallel. To see what changes if you
force an ordered path, [compare four routes on the same patch](head-to-head.md).
