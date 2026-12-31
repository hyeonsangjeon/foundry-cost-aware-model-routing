# 03 Dropping the two most expensive models {#03-dropping-two-expensive-models-lost-33-tasks}

We took `deep-reasoner` and `premium-max` out of the routing policy and ran the 100 tasks from
[experiment 01](01-hero.md) again. The selected models cost $0.73 instead of $1.66, but the pass rate
fell from 100% to 67%. The other 33 tasks no longer had a candidate that passed.

Like experiment 01, this is an offline simulation with made-up model names, and no model was called
(`measured=false`). Both policies used the same generated check results and example rates.

## Failures by task type {#where-the-33-failures-came-from}

On the review task `t-0010`, `mini-fast` and `balanced-pro` both failed lint. With the original policy the
router went on to `deep-reasoner`, which passed. With the [reduced policy](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/policies/cost-cut.yaml)
it had no candidates left to try.

| Task type | Candidates left, in order | Removed | New failures |
| --- | --- | --- | ---: |
| Plan (`plan`) | `swift-coder` → `balanced-pro` | `deep-reasoner` | 12 of 15 |
| Review (`validate`) | `mini-fast` → `balanced-pro` | `deep-reasoner` | 8 of 18 |
| Patch a repo (`repo_patch`) | `swift-coder` → `balanced-pro` | `deep-reasoner`, `premium-max` | 13 of 17 |
| Write code or tests (`generate`, `test`) | `mini-fast` → `swift-coder` → `balanced-pro` | None | 0 of 50 |

With the original policy, `deep-reasoner` passed 26 of these tasks and `premium-max` passed the other 7. The
reduced policy left every task at least two candidates, but on these 33 none of them passed.

!!! warning "Baselines for the 38.9% and 25.5% savings"
    The CLI reports a saving of 38.9% for the reduced policy and 25.5% for the original. It compares each
    policy with the most expensive candidates in that policy, so taking two models out also lowered the
    baseline, from $2.23 to $1.19. The two percentages can't be compared directly, and the reduced policy's
    pass rate is 33 percentage points lower as well.

??? info "Using the same checks for both policies"
    With `--synth`, the regression command merges the candidates of both policies and generates one set of
    check results. In that set the most expensive candidate for each task type always passes. When a policy
    leaves that candidate out, its next most expensive one isn't guaranteed to pass. If you ran the two
    policies separately, each would get fresh checks that its own last candidate always passes, and the 33
    failures wouldn't show up.

    Before rounding, the selected costs are $1.659167 and $0.727969. A task that fails still has a model in
    `chosen` and still adds that model's cost, so a name there doesn't mean the checks passed. With the
    reduced policy, [all 206 attempts](../manual/projection-results.md#results) add up to $1.238727.

## Reproduce offline

```bash
cost-router policy validate --policy experiments/policies/cost-cut.yaml
cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth
```

The first command reports that the policy file is valid. The second compares the two policies and prints the
drop in pass rate, but it doesn't exit with an error. In its output, `signals=shared-synth` means that both
policies used the same checks, and `coverage: 67.0%` is for the reduced policy, compared with 100% for the
original. Here `coverage` is the [task pass rate](../manual/glossary.md).

## Building it with the Foundry API {#foundry-api}

You can see what dropping a model does to a single task by setting `--candidates` in the
[sample on the experiment 01 page](01-hero.md#foundry-api). In the offline runs below, the hard task
`toll-schedule` costs less with two cheap deployments, but neither answer passes. With `gpt-5.4` added, the third
answer does. The task comes from experiments 11–13 and the model names are real, so you won't find either in the
table above.

```bash
# Free, on the stand-in server (two candidates)
python samples/foundry/try_in_order.py --task toll-schedule \
  --candidates gpt-5.4-nano,gpt-5.4-mini

# Free, on the stand-in server (the three default candidates)
python samples/foundry/try_in_order.py --task toll-schedule

# Calls your Azure deployments (billed)
python samples/foundry/try_in_order.py --task toll-schedule --live
```

```text title="Two candidates"
gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785

all attempts   $0.001001
```

```text title="Three candidates"
gpt-5.4-nano   failed  $0.000216
gpt-5.4-mini   failed  $0.000785
gpt-5.4        passed  $0.018442

all attempts   $0.019444
```

The answers come from the stand-in server, a small program on your own machine. We set it up so that the two
small models fail hard tasks, and it makes up the token counts, so these runs don't tell you how good the models
are or what they cost. The full file is
[`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py),
and you'll find other ways to choose a model in [Foundry API sample code](../manual/foundry-samples.md).

For the next experiment we kept every model and set up
[six tasks that only the most expensive candidate could pass](04-no-free-lunch.md).
