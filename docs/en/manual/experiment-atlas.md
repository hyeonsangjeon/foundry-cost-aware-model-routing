# Candidates and settings by task type

Each type of task has its own list of candidate models. `mini-fast` comes first on the list for
writing tests but isn't on the one for repository patches. The patch list starts with `swift-coder`
and is the only one with `premium-max`. The names are placeholders used in offline experiments 01–08
(`measured=false`), and none of them is a real deployment.

## Candidate order { #candidates }

The [default policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/policy/seed_policy.yaml)
sets the order, and each row reads from left to right. **Bold** marks the model selected for the
example task in that row, taken from the [five tasks in experiment 02](../lab-notebook/02-curated.md).
Another task of the same type can end up with a different model.

| Task type | Candidate order | Example |
| --- | --- | --- |
| `plan` | `swift-coder` → **`balanced-pro`** → `deep-reasoner` | `t-0004` Plan cursor pagination |
| `generate` | **`mini-fast`** → `swift-coder` → `balanced-pro` | `t-0001` Write `slugify` |
| `test` | `mini-fast` → `swift-coder` → **`balanced-pro`** | `t-0006` Write tests for `merge_intervals` |
| `validate` | **`mini-fast`** → `balanced-pro` → `deep-reasoner` | `t-0005` Review retry logic |
| `repo_patch` | `swift-coder` → **`balanced-pro`** → `deep-reasoner` → `premium-max` | `t-0003` Fix `parse_duration` |

The premium baseline in the offline experiments always uses the last candidate in the row. For tests
that is `balanced-pro`, and for planning it is `deep-reasoner`. No task type has all five models on
its list.

??? info "What the numbers in the policy file mean"
    The diagram is a key to the five names. It isn't the path of a single task or a list of rates.
    The settings that apply to each task type are in the table below it.

    ![The five placeholder models, from the lightweight mini-fast to premium-max](/foundry-cost-aware-model-routing/assets/models-ladder.svg)

    Each cell holds `prior_pass` / `prior_usd_resolved`, and the columns follow the candidate order
    above. `prior_pass` is an assumed chance of passing, which we use to generate synthetic checks.
    `prior_usd_resolved` is an assumed cost in dollars per solved task, and it decides the candidate
    order. Neither one was measured, and the second isn't what a single call costs.

    | Task type | First | Second | Third | Fourth |
    | --- | --- | --- | --- | --- |
    | `plan` | 0.55 / 0.40 | 0.72 / 1.10 | 0.86 / 2.80 | — |
    | `generate` | 0.74 / 0.12 | 0.80 / 0.35 | 0.88 / 1.05 | — |
    | `test` | 0.68 / 0.15 | 0.79 / 0.38 | 0.86 / 1.00 | — |
    | `validate` | 0.71 / 0.14 | 0.85 / 0.95 | 0.90 / 2.50 | — |
    | `repo_patch` | 0.48 / 0.55 | 0.66 / 1.40 | 0.79 / 3.10 | 0.82 / 5.20 |

## When all candidates are compared { #selection }

The offline router decides how to check a task before it looks at any results. It gives each task a
value from 0 to 1 based on difficulty, size and type. When the task value is at least
`budget.compare_min_value` (default `0.75`) and the task type has at least
`budget.min_compare_candidates` candidates (default `2`), it compares all of them. In every other
case it checks them in order. You can change both numbers in an [experiment file](experiments.md).

Experiments 05 and 06 show the two paths on the same task, `t-0003`. Both read the same file of saved
checks: the patch has to apply, compile, pass the tests and pass lint. In that file `swift-coder`
fails only the tests.

=== "Compare all candidates"

    `ensemble.yaml` in experiment 05 keeps the default threshold, so the whole row is checked in
    parallel. `compare_select()` picks the candidate that passes the largest fraction of checks.
    Three candidates tie here, and the one listed first in the policy wins.

    ```text
    t-0003 ┬─ swift-coder    3/4
           ├─ balanced-pro   4/4  ← chosen
           ├─ deep-reasoner  4/4
           └─ premium-max    4/4
    ```

=== "Check in order"

    `adaptive.yaml` in experiment 06 raises the threshold to `1.1`, which is above every task value.
    `ordered_select()` moves to the next candidate only after a failed check and stops at the first
    pass.

    ```text
    t-0003 → swift-coder  3/4 → balanced-pro  4/4  ← stop
    ```

On both paths the trace names one model as `chosen`. If no candidate passes, that is the attempt
with the best score, and its `accepted` flag is false. The offline total counts the cost of the
chosen model and leaves out the other `attempts`.

??? note "How the task type and task value are set"
    `src/router/classify.py` uses `class` or `task_class` if the task has one. Without either, a
    change of at least 40 lines counts as `repo_patch`. For smaller changes it looks for keywords
    about patching, tests, validation and planning, in that order, and uses `generate` if it finds
    none.

    `src/router/budget.py` uses a numeric `value` if the task has one. Otherwise it starts from the
    difficulty: 0.25 for easy, 0.55 for medium, 0.85 for hard and 0.40 for unknown. It adds 0.05 for
    100–399 changed lines or 0.15 for 400 or more, and another 0.05 if the task is labeled
    `repo_patch`. The value always stays between 0 and 1. `t-0003` is a medium patch of 428 lines,
    so it gets 0.55 + 0.15 + 0.05 = 0.75.

### Picking once, before any checks { #model-router-one-pick-vs-observe-and-escalate }

`single_call` is a separate approach that we use for comparison, and the two settings above don't
affect it. `single_call_pick()` in `src/router/baseline.py` multiplies the task value by the number
of candidates and rounds down. The result is a position in the list, counted from zero and never
past the last candidate. For `t-0003`, `0.75 × 4 = 3` selects `premium-max` before any checks run,
and no other candidate is tried.

## Experiment files and settings { #configuration }

All of the [experiment YAML files](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/experiments)
read their tasks from `samples/telemetry/mixed-coding-workload.sample.jsonl`. With
`dataset.synth: true`, checks are generated for all 100 tasks and the last candidate always passes.
With `false`, a run covers only the task IDs in the file named by `dataset.signals`.

| File in `experiments/` | Check file in `samples/responses/`, or setting | Checked in order / compared |
| --- | --- | ---: |
| `hero.yaml`, `single-call.yaml` | `synth: true` | 74 / 26 |
| `curated.yaml` | `routing-signals.sample.json` | 4 / 1 |
| `limits.yaml` | `hard-tasks-signals.sample.json` | 0 / 6 |
| `ensemble.yaml` | `ensemble-fanout-signals.sample.json` | 0 / 6 |
| `adaptive.yaml` | Same file as `ensemble.yaml`, with threshold `1.1` | 6 / 0 |

These counts are for tasks that went through the offline router, so they don't include the single
pick in `single-call.yaml`. In `limits.yaml` only the last candidate passes. All six of its tasks are
above the threshold, so every candidate is compared and nothing is retried in order.

- For the policy, the router uses the file in `policy` if there is one, then `COST_ROUTER_POLICY`,
  then the default policy. The [reduced policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)
  removes `deep-reasoner` from planning, validation and patches, and `premium-max` from patches.
  `policy regression --synth` generates one set of checks from both policies together, so the model
  that moves into last place in the reduced policy doesn't pass automatically.
- For rates, `pricing` defaults to `samples/pricing/illustrative.yaml`. The replay works out each
  cost from token counts and these example rates, and ignores the `cost_usd` values saved in the
  check files.
- The [`expect` settings](experiments.md) test the outcome of a run and have no effect on which
  model is picked. In `limits.yaml`, `max_delta_pct: 0.0` fails the run if it shows any saving. In
  `single-call.yaml`, `min_escalation_gain: 0.30` requires a pass rate at least 30 percentage points
  above picking once.

??? note "How real model names are recorded"
    None of the names above maps to a deployed model. When we call Foundry, the name of the model
    that answered comes from `response.model`. In [experiment 09](../lab-notebook/09-live-routing-proof.md),
    replies from one `model-router` deployment named `gpt-5.4-2026-03-05` three times and
    `grok-4-1-fast-reasoning` twice (`measured=true`). That run didn't test the default policy, and
    its recorded costs left out the router's markup for input tokens.

    ![A request signs in through Entra and goes to one deployment, and response.model names the model that answered](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)

## Inspect a decision

```bash
cost-router policy show
cost-router route-once --task-id t-0006
cost-router route-once --task-id t-0003
```

Compare `mode`, `attempts` and `chosen` in the output. Both tasks select `balanced-pro`, but the
first gets there in order after two failures, and the second compares all its candidates in parallel.
[Comparing four approaches on one task](head-to-head.md) shows what changes when the second task's
candidates are tried in order too.

## Building it with the Foundry API {#foundry-api}

This sample applies the [rule for comparing all candidates](#selection) to deployments of real models. It
works out the task value with the same function as the offline router and uses that router's defaults, a
threshold of `0.75` and a minimum of two candidates. The tasks come from experiments 11–13 and don't give a
number of changed lines or a `class`, so their value depends on difficulty alone. Only the hard ones reach
the threshold.

```python title="samples/foundry/choose_approach.py"
--8<-- "samples/foundry/choose_approach.py:choose"
```

```bash
# Free, on the stand-in server
python samples/foundry/choose_approach.py --task braid-channels
python samples/foundry/choose_approach.py --task toll-schedule

# Makes 3 calls to your Azure deployments (billed)
python samples/foundry/choose_approach.py --task toll-schedule --live
```

```text title="braid-channels"
value:     0.55 (medium)
threshold: 0.75

gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410  kept

all 2 calls    $0.000493
```

```text title="toll-schedule"
value:     0.85 (hard)
threshold: 0.75

gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785
gpt-5.4        passed  $0.018442  kept

all 3 calls    $0.019444
```

`braid-channels` is a medium task, so the sample calls one deployment at a time and stops at the second,
which passes. `toll-schedule` is hard, so the sample sends it to all three at once. When several answers
pass, the offline router takes the candidate listed first in the policy. The sample compares what the
answers cost and puts `kept` next to the cheapest one that passed. The costs above are examples, because a
stand-in server on your own machine makes up the token counts.

The sample doesn't look at the task type. It uses the list in `--candidates` for every task, so pass a
different list when you run a task of another type. `--threshold` is the same setting as
`budget.compare_min_value` in an experiment file. The code above is part of
[`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py).
For other ways to choose a model, see [Foundry API sample code](foundry-samples.md#approaches).
