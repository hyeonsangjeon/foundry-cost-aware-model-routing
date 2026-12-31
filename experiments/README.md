# Experiments

The experiments in this folder all test the same idea. For each task the router starts with
the cheapest candidate model, looks up the check results we prepared for it, and moves to a
stronger model only when a check failed. On high-value tasks a budget gate can tell it to
compare all the candidates instead. The cost is compared with the premium baseline, which
uses the most expensive candidate on every task and which the CLI labels `naive`. An arm is
one strategy scored on the same workload.

A named experiment is a small YAML file. It fixes a workload, its offline check results
(saved or generated), the rates and a policy. Its `expect` block sets the limits the result
has to stay within, and the command fails if a run ends up outside them.

Everything on this page runs offline, gives the same result every time and is labeled
`measured = false`. The costs are projections from synthetic data, and no model is called, so
they can't tell you what a real deployment would cost. For results from real calls, see
experiments 09, 10, 12 and 13 in [All 13 experiments](../docs/en/lab-notebook/index.md).
Experiment 11 made real calls too, but we voided it because too few of the Quality answers
could be graded.

## Run

```bash
cost-router hero                 # the default experiment (experiments/hero.yaml)
cost-router experiment list      # list every experiment
cost-router experiment run curated
cost-router experiment run ensemble  # calls every candidate: 100% pass rate, -47%, but all calls cost 3.74x the selected ones
cost-router experiment run adaptive  # tries candidates in order: same pass rate and saving, extra-call ratio 0.00x
cost-router experiment run limits    # six hard tasks where routing saves 0%
cost-router experiment run single-call  # picking once passes 52% of the tasks, checking first passes 100%
cost-router experiment run hero --json
```

`cost-router experiment list` prints six experiments. The other seven write-ups in the lab
notebook have no `experiments/*.yaml` file. They use other commands, such as
`policy regression`, `foundry arena` and the ones for measured runs.

`cost-router hero --serve` runs the default experiment and then starts the offline dashboard,
where you can follow the routing decisions.

## Tasks where routing saves nothing

`limits.yaml` has six hard tasks where only the most expensive candidate passes every offline
check. The router compares all the candidates and selects that one each time, so the pass rate
is 100% and the saving is 0%. The `expect` block sets a limit on both sides
(`min_coverage: 1.0` and `max_delta_pct: 0.0`), and CI fails if this workload ever reports a
saving.

```bash
cost-router experiment run limits
# coverage 100.0% · saved 0.0%
```

If your own tasks look like these, don't expect routing to save money. You would still get a
check on every answer, and you can keep a record of each decision.
[04 Six tasks where routing saved nothing](../docs/en/lab-notebook/04-no-free-lunch.md) goes
through the tasks one by one.

## What it costs to call every candidate

`ensemble.yaml` has six high-value tasks that more than one model can pass. The budget gate
puts all six in compare mode, so the router checks every candidate and keeps the cheapest one
that passes. The projected cost counts only the selected answers, and
`src/router/metrics.py` adds up what all the candidates cost:

```bash
cost-router experiment run ensemble
# coverage 100.0% · saved 47.0%. The selected answers cost $0.13, but checking every
# candidate on the 6 tasks costs $0.50. That is $0.36 more, or 3.74x in total.
cost-router metrics emit ensemble                        # metric records for Azure Monitor / OpenTelemetry
cost-router experiment run ensemble --metrics-store runs.jsonl  # save the run to a history file
cost-router metrics history --store runs.jsonl           # read the saved runs
```

Those three dollar amounts are rounded. At full precision the run reports
`fanout_usd 0.496812`, `winner_usd 0.132801` and `ensemble_tax_usd 0.364011`, and the `3.74x`
is `fanout_usd / winner_usd`. If you subtract the two rounded amounts you get `$0.37`, because
the program subtracts first and rounds afterwards.

`FoundryMetricsEmitter` turns a run into Azure Monitor / OpenTelemetry records, labeled
`measured = false`. It passes them on only if you give it a sink, so by default nothing goes
over the network.

Work out what the extra calls would cost before you call every candidate by default. On these
six tasks all the calls together cost 3.74× as much as the selected ones, and trying the
candidates one at a time reached the same pass rate.
[05 What it costs to call every candidate](../docs/en/lab-notebook/05-ensemble-fanout.md) lists
the costs for each task.

## The threshold for comparing every candidate

`adaptive.yaml` runs the same six tasks with one setting changed. The budget gate compares all
the candidates only when a task's value reaches `compare_min_value`, so a higher threshold
means fewer comparisons. `adaptive.yaml` sets it to `1.1`, above the value of every task, and
the router tries the candidates in price order instead. The pass rate (100%) and the saving on
the selected answers (47%) stay the same, and the extra cost of comparing drops to `$0.00`.
The attempts that fail along the way cost about $0.05. The `expect` block adds a
`max_tax_ratio` limit, so CI fails if the comparisons come back.

```yaml
budget:
  compare_min_value: 1.1      # above the value of every task, so nothing is compared
  min_compare_candidates: 2
expect:
  max_tax_ratio: 0.01         # cost of all compared candidates / cost of the selected ones
```

```bash
cost-router experiment run adaptive
# coverage 100.0% · saved 47.0% · extra-call ratio 0.00x
```

The dashboard shows these tasks at several thresholds (`/fanout-sweep`). As the threshold
rises, the extra-call ratio drops to zero while the pass rate and the saving stay the same. On
tasks like these it makes sense to keep the comparison off by default and turn it on only where
a task's value calls for it. The attempts on each task are in
[06 Stopping at the first pass](../docs/en/lab-notebook/06-fanout-dial.md).

## Removing the expensive models from a policy

`experiments/policies/` has candidate policies to compare with the bundled one.
`cost-cut.yaml` removes the two most expensive models, which makes it look cheaper. The
comparison also shows how much of the pass rate goes with them:

```bash
cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth
# coverage: 67.0% (base 100.0%). A third of the tasks no longer have a model that passes.
```

Dropping an expensive model always looks cheaper, so compare costs only between policies with
the same pass rate.
[03 Dropping two expensive models lost 33 tasks](../docs/en/lab-notebook/03-coverage-cliff.md)
shows which types of task failed.

## Picking once versus checking first

Azure AI Foundry's Model Router picks one model per prompt, in a single call, before any
answer exists. `single-call.yaml` adds a simple rule of that kind as a fifth arm. It picks one
model per task and doesn't try another when a check fails. The experiment compares its pass
rate with that of checking the answers first:

```bash
cost-router experiment run single-call
# coverage 100.0% · saved 25.5% · escalation_gain: +48.0 percentage points ≥ 30.0 percentage points
```

The rule behind `single_call` is our own (`measured=false`, `equivalent=illustrative`) and says
nothing about how Azure chooses. To score the choices of a real deployment on the same offline
tasks, use the adapter `router.foundry_router.FoundryModelRouter`. It reads these settings from
the environment, and you pass it the client that makes the calls:

```bash
export AZURE_AI_FOUNDRY_ENDPOINT=...          # or AZURE_OPENAI_ENDPOINT
export AZURE_AI_FOUNDRY_MODEL_ROUTER=...      # the Model Router deployment name
export AZURE_AI_FOUNDRY_API_KEY=...           # or AZURE_OPENAI_API_KEY
```

Without the settings and a client, the offline rule is used instead. With a live deployment
only the choice of model is real, and the cost and pass rate remain offline projections
(`measured=false`). The choices in `samples/responses/model-router-choices.sample.json` are
examples we made up.

On this workload, picking once leaves 48% of the tasks unsolved. Checking first solves them
all, at about the same cost if you count only the selected answers. The command prints the
difference as `+48.0 percentage points`. The notes are in
[07 Picking once versus checking first](../docs/en/lab-notebook/07-model-router.md).

### Arm naming (`single_call`, formerly `model_router`)

The arm that picks once is called `single_call`. Its earlier name, `model_router`, still works
as an alias:

| current | alias (still works) |
| --- | --- |
| experiment `single-call` (`single-call.yaml`) | `cost-router experiment run model-router` |
| strategy key `single_call` | `model_router` (emitted alongside it) |
| `single_call_pick()` / `single_call_summary()` | `model_router_pick()` / `model_router_summary()` |

Only the name of the offline arm changed. The Azure deployment name `model-router` and the
sample file `model-router-choices.sample.json` are the same as before.

## Fields

| field | meaning |
| --- | --- |
| `name` / `title` / `summary` | the experiment's name and its description |
| `dataset.workload` | workload JSONL (default: bundled sample) |
| `dataset.signals` | JSON file with the offline check results. With `null` the five example tasks are used, unless `synth` is on |
| `dataset.synth` | `true` generates the check results, the same ones on every run |
| `policy` / `pricing` | policy and pricing YAML (default: bundled) |
| `budget.compare_min_value` | optional threshold. All candidates are compared only when the task value is at least this. Raise it to compare on fewer tasks (see `adaptive.yaml`) |
| `budget.min_compare_candidates` | optional. How many candidates a task needs before they are compared |
| `spotlight` | the task the run highlights: `auto`, a `task_id`, or `none` |
| `expect.min_coverage` | the pass rate must be at least this |
| `expect.min_delta_pct` | the selected answers must cost at least this much less than the premium baseline, as a fraction |
| `expect.max_delta_pct` | optional upper limit on that saving, to catch one that can't be real (see `limits.yaml`) |
| `expect.max_tax_ratio` | optional limit on the cost of comparing. The cost of all compared candidates divided by the cost of the selected ones must not exceed this (see `adaptive.yaml`) |
| `expect.min_escalation_gain` | optional. The router's pass rate minus the `single_call` arm's must be at least this, as a fraction, so 0.30 is 30 percentage points (see `single-call.yaml`) |
| `expect.min_tasks` | minimum tasks the run must cover |

`min_coverage` and the `coverage` line in the CLI output both mean the offline pass rate, which
is the number of tasks a model passed divided by the number of tasks counted. The measured runs
also report grading coverage, which counts the attempts that could be graded. The
[glossary](../docs/en/manual/glossary.md) explains the difference. In the CLI output, checking
first is called `observe-then-escalate` and the gain is given in `percentage points`.

---

한국어 매뉴얼과 실험 노트는 문서 사이트의 한국어 판에 있습니다.
<https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/>
(English: <https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/>)
