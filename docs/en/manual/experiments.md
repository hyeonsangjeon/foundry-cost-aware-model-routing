# Test a routing rule with YAML

Try the same six tasks two ways: compare all candidates, or stop at the first one that passes. After [installing the CLI](install.md), run these examples from the repository root. They use saved checks and illustrative prices, not model calls.

```bash
cost-router experiment run ensemble
cost-router experiment run adaptive
```

## Check what changed

Both examples should show `reproducibility  PASS`, six tasks and a 100% pass rate. Both select `swift-coder` on `t-0032`, but for different reasons.

| Example | What happens on `t-0032` |
| --- | --- |
| `ensemble` | Scores all three candidates. `swift-coder` and `balanced-pro` both pass. Policy order breaks the tie (`tie-broken`). |
| `adaptive` | `mini-fast` fails the compile and test checks. `swift-coder` passes, so the router stops (`escalated`). |

The $0.13 in both summaries counts **only the selected models**. Add `--json` and look at `summary.fanout`: all 20 attempts across the six tasks in `ensemble` would cost about $0.50, or 3.74 times the selected-model cost. `adaptive` makes no parallel comparisons. That does not make sequential retries free.

## Change one threshold

Save this as `one-at-a-time.yaml` in the repository root. The `signals` file supplies checks for six of the 100 workload rows.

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

The router compares candidates only when there are at least two **and** the task value meets the threshold. Values range from 0 to 1, so `1.1` forces ordered attempts. This `budget` controls **how to select**, not dollars.

Now change just `compare_min_value` to `0`. Run the same command. Expect `FAIL`: the parallel cost ratio now exceeds `max_tax_ratio`. The command exits with code `1`. An `expect` failure flags the experiment; it does not retry a task.

**Next:** [See the effect of intermediate thresholds](../lab-notebook/06-fanout-dial.md) or choose another example from the [experiment board](../lab-notebook/index.md).

## YAML reference

Use absolute paths or paths relative to the repository root, not the YAML file. `cost-router experiment list` finds files under `experiments/`. Run by filename without the extension, or pass a path as above.

| Field | Meaning |
| --- | --- |
| `name`, `title`, `summary` | Name (defaults to the filename without its extension) and optional display text |
| `dataset.workload` | Task JSONL. Omit for the bundled 100 rows. |
| `dataset.signals` | JSON check results by task and candidate. Omit for the five example tasks. |
| `dataset.synth` | `true` generates repeatable checks for every task and ignores `signals`. Setting `signals: null` alone does not enable this. |
| `policy` | Candidate order by task class. Defaults to `COST_ROUTER_POLICY` if set, otherwise `src/policy/seed_policy.yaml`. |
| `pricing` | Rate table, default `samples/pricing/illustrative.yaml`. Changing prices never turns a simulation into a measurement. |
| `budget.compare_min_value` | Minimum task value for comparing all candidates (default `0.75`) |
| `budget.min_compare_candidates` | Minimum candidate count (default `2`) |
| `spotlight` | A task ID, `none` to hide it, or `auto` to show the passing task with the largest premium-to-selected cost ratio |

??? info "Set minimums and maximums under expect"
    Fractions use `0.20` for 20%. The baseline always selects the most expensive candidate for each task.

    | Key | Check |
    | --- | --- |
    | `min_tasks` | Minimum number of tasks evaluated |
    | `min_coverage` | Minimum task pass rate |
    | `min_delta_pct` | Minimum reduction in selected-model cost versus the baseline |
    | `max_delta_pct` | Maximum permitted reduction, e.g. `0` in `limits.yaml` |
    | `max_tax_ratio` | Maximum ratio of all candidate costs to selected costs for tasks compared in parallel. Zero when none are compared. |
    | `min_escalation_gain` | Minimum pass-rate gain over choosing once (`single_call`). `0.30` means 30 percentage points. |

    For the 100-task configuration, copy [`experiments/hero.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/experiments/hero.yaml) to `experiments/my-workload.yaml`, change `name` and the inputs, then run `cost-router experiment run my-workload`. `--json` shows each result under `checks`.

??? info "Score one model choice per task"
    [Experiment 07](../lab-notebook/07-model-router.md) picks one model up front using task difficulty. `cost-router foundry router --json` compares that rule with five saved examples. Despite `decisions=recorded`, the bundled choices, such as `premium-max` for `t-0003`, are illustrative, not evidence of what Azure Model Router chose.

    A snapshot captured from Azure has `labels.captured_from=live`. Even then, if a choice is missing or not in the policy, the offline score uses the difficulty rule instead.

    For a custom integration, `router.foundry_router.FoundryModelRouter` needs an injected `client`, `AZURE_AI_FOUNDRY_ENDPOINT` and `AZURE_AI_FOUNDRY_MODEL_ROUTER` (aliases `AZURE_OPENAI_ENDPOINT` and `AZURE_MODEL_ROUTER_DEPLOYMENT`). For key authentication, the adapter reads `AZURE_AI_FOUNDRY_API_KEY` or `AZURE_OPENAI_API_KEY` from the environment.

    A live client can incur charges. Replacing only the model choice still leaves the offline cost and pass rate at `measured=false`. For actual usage, [prepare a measured run](run-plan.md).
