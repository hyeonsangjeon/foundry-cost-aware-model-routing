# Preview your own prompts

Before you send a prompt anywhere, you can write it down as a task and preview the text, the candidate models and the estimated cost. You need the [CLI](install.md) and a text editor. The preview makes no model calls and works without an Azure account.

## Try one task

Save this single line as `sum.jsonl` in the repository root. A JSONL file has one complete JSON object on each line. Use example data here and keep secrets out of the file.

```json
{"task_id":"sum","class":"generate","system_prompt":"Reply with a number.","user_prompt":"2 + 2 = ?","validation":{"type":"equals","value":"4"}}
```

This command estimates the cost of sending the task once to each of two models:

```bash
cost-router measure catalog --workload sum.jsonl \
  --candidates gpt-5.4-mini,gpt-5.4 --n 1 \
  --pricing samples/pricing/foundry-5series.yaml
```

The output should include `tasks=1  graded=1  ungraded=0` and `pass if: output equals '4'`. `graded=1` counts the tasks that have a rule, and no answer has been checked at this point. The table at the end estimates two calls, one to `gpt-5.4-mini` and one to `gpt-5.4`. The command doesn't call either model or choose between them.

The CLI also prints a notice that `measure catalog` uses an older way of reading settings. That's fine for looking over the full prompts and checking the rules, but the command can't create or approve a run plan.

## Add another task

Every line needs its own `task_id`. When you change `user_prompt`, change the `validation` that goes with it. You can also add a `tokens` object with your own estimates for `input`, `cached`, `output` and `reasoning`. Without it, the preview uses default estimates.

| Check | What to fill in |
| --- | --- |
| `equals`, `contains`, `not_contains` | A string in `value`. Case is ignored unless you set `case_sensitive: true`. `equals` also trims surrounding spaces by default. |
| `regex` | A `pattern`. In JSON, write it like `def\\s+solve`. |
| `nonempty`, `json_valid` | Nothing else |
| `all`, `any` | A `rules` list with at least one rule. `all` needs every rule to pass, and `any` needs one. |

For example, this `validation` passes if the answer defines a function and contains no `TODO`:

```json
{"type":"all","rules":[{"type":"regex","pattern":"def\\s+solve"},{"type":"not_contains","value":"TODO"}]}
```

Run the preview again after each edit. An unknown rule type or an invalid regular expression fails as soon as the file is loaded. Changing a prompt or a rule also changes `workload_fingerprint`, so treat the edited file as a new workload.

A rule that shows up in the preview doesn't turn on grading. To have code graded, [choose a sample that comes with a grader](workload-inventory.md). To run your own prompts, prepare a plan as described below.

## Prepare an Azure run plan

Run `cost-router config init` once to create `.foundry.local.yaml`. Make your changes in that file and leave `foundry.example.yaml` alone. Keep credentials out of the YAML. File paths in the plan are relative to the folder the plan is in.

| Where to edit | What to set |
| --- | --- |
| `foundry` and `arms` | Your endpoint and the deployments to call. A direct call names one specific deployment. With a router deployment, a different model can answer each prompt. |
| `benchmark.workload` | `sum.jsonl` for this example, or a prompt file you have reviewed |
| `benchmark.rate_card` | The rate card for your deployments, including the router's input markup for routed calls. `samples/pricing/rate-card-v2.example.yaml` is an example. |
| `benchmark.repetitions` and `benchmark.budget_usd` | How many times each arm repeats a task, and a spending limit above zero |
| `benchmark.retry.max_retries` | How many times to retry after HTTP `429` or `5xx`. Timeouts and wrong answers aren't retried. The template sets this to `0`. |

The plan uses only its own `arms` and rate card. It doesn't pick up the two candidates from the preview, a [model selection](fleet.md) or an [offline experiment](experiments.md).

```bash
cost-router benchmark plan --config .foundry.local.yaml
```

This command is offline too. In its output, check the workload, deployments, budget, planned cells (tasks × arms × repeats) and `plan_hash`. The template starts out with `run_mode: smoke` and a single `model-router` deployment, so it doesn't compare the two models from the preview. If something is wrong, edit the plan and run the command again.

## Review and approve {#browser-run-screen}

For a paid comparison, finish the [Azure setup](foundry-setup.md) and the [run plan](run-plan.md) first. Set `template: false` only after you have replaced the placeholders. Review the exact plan you're going to pay for.

- To work in the browser, start the server with `cost-router dashboard --live --config .foundry.local.yaml` and use the [local approval screen](dashboard.md#approved-run). Starting the server doesn't start the run.
- To run a prepared benchmark from the terminal, set `APPROVED_PLAN_HASH` to the `sha256:…` value you reviewed. The command below **sends the prompts and can cost money**.

```bash
cost-router benchmark run --config .foundry.local.yaml \
  --live --approve-plan "$APPROVED_PLAN_HASH"
```

??? info "What a benchmark needs before code is graded"
    The CLI and the browser grade code when the plan has `run_mode: benchmark` and `benchmark.grader.kind: exec-signals`, and the workload's folder has a `harness/grade.py`, as in `benchmarks/original-coding/`. The one-line example above has no grader, and smoke runs aren't graded.

    A benchmark also needs a fixed rate card, `benchmark.smoke_authorization_ceiling_usd: null`, a written evaluation method and a preregistered plan, which the [measurement protocol](measurement-protocol.md) explains. If you change a prompt, deployment, rate or budget, the plan hash changes and the plan needs a new review.

??? info "Other preview inputs"
    With `--fleet samples/fleet/foundry-5series.fleet.yaml` instead of `--candidates`, the preview estimates the cost of the models listed under `ensemble`. `--n` sets how many times each task repeats, and `--budget-usd` compares the estimate with a limit.

    Paths you pass to `measure catalog` take priority over `FOUNDRY_FLEET_PATH` and `FOUNDRY_PRICING_PATH`, which can also be set as `COST_ROUTER_FLEET` and `COST_ROUTER_PRICING`. To use your own rates in the older format, start from a copy of `samples/pricing/your-tenant.example.yaml`. The older `measure run --live` command can't run an approved plan.

??? example "Verify a finished run and prepare a shareable summary"
    Set `RUN_DIR` to the folder the run was saved in. For a browser run that is `results/cockpit/<run-id>/`, and for a CLI benchmark it is `<artifacts.local_root>/run/<run-id>/`.

    ```bash
    cost-router measure replay --run "$RUN_DIR"
    cost-router measure publish --run "$RUN_DIR"
    ```

    The first command should end with `status: PASS`. It verifies the saved data and doesn't say whether the answers are right. A partial run can pass as well, so check whether yours is complete. `publish` masks your tenant's rates and writes a JSON file under `results/published/`. Review the file before you share it. Neither command calls Azure.

## Building it with the Foundry API {#foundry-api}

If you only want to see what a model does with one prompt, you can skip the run plan and pass the text to `first_call.py` with `--prompt`. It sends that text as a single `user` message and ignores your task file, so there's no system prompt and nothing checks the answer.

```python title="samples/foundry/first_call.py"
--8<-- "samples/foundry/first_call.py:call"
```

```bash
python samples/foundry/first_call.py --prompt "2 + 2 = ?"          # free, on the stand-in server
python samples/foundry/first_call.py --prompt "2 + 2 = ?" --live   # calls your Azure deployment (billed)
```

By default a small stand-in server on your own machine answers. It knows only the coding tasks in this repository and answers every other prompt with the sentence below, so you need `--live` for a real answer.

```text
This is an offline reply. Call Azure to ask a real model.
```

With `--live` the prompt goes to Azure right away, with no approval step, so keep secrets and private data out of it, as you would in the task file. The full file is [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py), and [Foundry API sample code](foundry-samples.md) covers installation and the `.env` settings.
