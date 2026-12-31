# Test a routing rule with YAML

These two examples run the same six tasks with different rules. One compares every candidate, and the other stops at the first one that passes. After [installing the CLI](install.md), run them from the repository root. They use saved check results and illustrative rates and make no model calls.

```bash
cost-router experiment run ensemble
cost-router experiment run adaptive
```

## Compare the two results

Both should show `reproducibility  PASS`, six tasks and a 100% pass rate. They also agree on `swift-coder` for `t-0032`, but they get there in different ways.

| Example | What happens on `t-0032` |
| --- | --- |
| `ensemble` | The router scores all three candidates. `swift-coder` and `balanced-pro` both pass, and the tie goes to `swift-coder` because the policy lists it before `balanced-pro` (`tie-broken`). |
| `adaptive` | `mini-fast` fails the compile and test checks. The router tries `swift-coder` next, which passes, and stops (`escalated`). |

The $0.13 in both summaries counts only the selected models. To see what the rest would cost, add `--json` and look at `summary.fanout`. In `ensemble`, all 20 attempts across the six tasks would cost about $0.50, which is 3.74 times the cost of the selected models. `adaptive` compares nothing in parallel, so its cost there is zero. That figure leaves out the attempts that fail along the way, which would cost money too.

## Change one threshold

Save this as `one-at-a-time.yaml` in the repository root. The workload has 100 tasks, and the `signals` file has check results for six of them.

```yaml
name: one-at-a-time
dataset:
  workload: samples/telemetry/mixed-coding-workload.sample.jsonl
  signals: samples/responses/ensemble-fanout-signals.sample.json
  synth: false
budget:
  compare_min_value: 1.1
  min_compare_candidates: 2
spotlight: t-0032
expect:
  min_tasks: 6
  min_coverage: 1.0
  min_delta_pct: 0.40
  max_tax_ratio: 0.01
```

```bash
cost-router experiment run ./one-at-a-time.yaml
```

The output should show `reproducibility  PASS` again. The router compares candidates only when a task has at least two of them and its value reaches the threshold. A task's value is a score from 0 to 1, so with `1.1` the router always tries candidates in order. The `budget` block here controls how a model is selected and has nothing to do with dollars.

Change `compare_min_value` to `0` and run the same command again. With that setting the router compares candidates on every task, and the cost ratio goes over `max_tax_ratio`. The command prints `FAIL` and exits with code `1`. The `expect` block only judges the experiment as a whole. Missing one of its limits doesn't make the router retry a task.

The lab notes show [what happens at thresholds in between](../lab-notebook/06-fanout-dial.md), and the [experiment board](../lab-notebook/index.md) has the other examples.

## YAML reference

Paths in the YAML can be absolute or relative to the repository root. They aren't resolved from the folder the YAML file is in. `cost-router experiment list` shows the files under `experiments/`. You can run one of those by its filename without the extension, or pass a path as in the example above.

| Field | Meaning |
| --- | --- |
| `name`, `title`, `summary` | The experiment's name and optional display text. If `name` is missing, the filename without its extension is used. |
| `dataset.workload` | A JSONL file of tasks. Leave it out to use the bundled 100 tasks. |
| `dataset.signals` | A JSON file of check results for each task and candidate. Leave it out to use the five example tasks. |
| `dataset.synth` | `true` generates check results for every task, the same ones on every run, and ignores `signals`. Setting `signals: null` on its own doesn't turn this on. |
| `policy` | The candidate order for each task type. If you leave it out, the router uses `COST_ROUTER_POLICY` when it's set and `src/policy/seed_policy.yaml` otherwise. |
| `pricing` | The rate card. The default is `samples/pricing/illustrative.yaml`. Putting in real rates doesn't turn a simulation into a measurement. |
| `budget.compare_min_value` | The lowest task value at which all candidates are compared (default `0.75`) |
| `budget.min_compare_candidates` | How many candidates a task needs before they are compared (default `2`) |
| `spotlight` | The task to highlight in the output. Give a task ID, `none` to leave it out, or `auto` for the passing task with the largest ratio between the cost of its most expensive candidate and the cost of the selected one. |

??? info "Set minimums and maximums under expect"
    Write 20% as `0.20`. The baseline is always the most expensive candidate for each task.

    | Key | Check |
    | --- | --- |
    | `min_tasks` | At least this many tasks were evaluated |
    | `min_coverage` | The task pass rate is at least this high |
    | `min_delta_pct` | The selected models cost at least this much less than the baseline |
    | `max_delta_pct` | The saving is no larger than this. `limits.yaml` sets it to `0`. |
    | `max_tax_ratio` | On tasks compared in parallel, all candidates together cost no more than this many times the selected ones. The ratio is zero if nothing was compared. |
    | `min_escalation_gain` | The pass rate is at least this much higher than with picking once (`single_call`). `0.30` means 30 percentage points. |

    To build your own version of the 100-task experiment, copy [`experiments/hero.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/hero.yaml) to `experiments/my-workload.yaml`, change `name` and the inputs, and run `cost-router experiment run my-workload`. With `--json`, the result of each check is listed under `checks`.

??? info "Score one model choice per task"
    [Experiment 07](../lab-notebook/07-model-router.md) picks one model up front based on how hard the task is. `cost-router foundry router --json` compares that rule with five saved choices. The output says `decisions=recorded`, but the bundled choices, such as `premium-max` for `t-0003`, are examples we made up. They don't show what Azure Model Router chose.

    A file captured from Azure has `labels.captured_from=live`. If a choice is missing from that file, or names a model that isn't in the policy, the offline score uses the difficulty rule for that task.

    If you write your own integration, call `from_env` on `router.foundry_router.FoundryModelRouter` and pass it a `client`. It reads the endpoint and deployment from `AZURE_AI_FOUNDRY_ENDPOINT` and `AZURE_AI_FOUNDRY_MODEL_ROUTER`. `AZURE_OPENAI_ENDPOINT` and `AZURE_MODEL_ROUTER_DEPLOYMENT` work as alternative names for those two. For key authentication, it also reads `AZURE_AI_FOUNDRY_API_KEY` or `AZURE_OPENAI_API_KEY`.

    A client that calls Azure can cost money. It replaces only the model choice, so the cost and pass rate in the result remain simulated (`measured=false`). To measure real usage, [prepare a run plan](run-plan.md).
