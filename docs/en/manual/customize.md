# Preview your own prompts

Write one task and check which prompts, candidate models and prices would be used **before sending anything**. You need the [installed CLI](install.md) and a text editor. No Azure account is needed for the preview.

## Try one task

In the repository root, save this single line as `sum.jsonl`. JSONL uses one complete JSON object per line. Use example data, not secrets.

```json
{"task_id":"sum","class":"generate","system_prompt":"Reply with a number.","user_prompt":"2 + 2 = ?","validation":{"type":"equals","value":"4"}}
```

Estimate the same task once for each of two models:

```bash
cost-router measure catalog --workload sum.jsonl \
  --candidates gpt-5.4-mini,gpt-5.4 --n 1 \
  --pricing samples/pricing/foundry-5series.yaml
```

Check for `tasks=1  graded=1  ungraded=0` and `pass if: output equals '4'`. Here `graded=1` means **one rule was found**, not that an answer passed. The table estimates two calls, one to `gpt-5.4-mini` and one to `gpt-5.4`. Neither was called or selected.

The CLI warns that `measure catalog` uses older settings. It is useful for reading the full prompts and checking rules, but it does not create or approve a run plan.

## Add another task

Give each line a unique `task_id`. Change `user_prompt` and the corresponding `validation` together. The optional `tokens` object supplies estimates for `input`, `cached`, `output` and `reasoning`. Without it, the preview uses defaults.

| Check | Fields |
| --- | --- |
| `equals`, `contains`, `not_contains` | String `value`. Matching ignores case unless `case_sensitive: true`. `equals` trims spaces by default. |
| `regex` | A `pattern`, such as `def\\s+solve` in JSON |
| `nonempty`, `json_valid` | No extra fields |
| `all`, `any` | Nonempty `rules` list. Require every rule or at least one. |

For example, this `validation` requires a function definition without a `TODO`:

```json
{"type":"all","rules":[{"type":"regex","pattern":"def\\s+solve"},{"type":"not_contains","value":"TODO"}]}
```

Run the preview again. Unknown rule types and invalid regular expressions fail at load time. A changed prompt or rule changes `workload_fingerprint`, so treat it as a new workload.

**Next:** [Choose a sample with a grader](workload-inventory.md) to evaluate code, or prepare your own plan below. A rule in the catalog alone does not turn on answer grading.

## Prepare an Azure run plan

Run `cost-router config init` once to create `.foundry.local.yaml`. Edit the local file, not `foundry.example.yaml`. Keep credentials out of YAML. File paths in this plan are relative to its directory.

| Where to edit | What to set |
| --- | --- |
| `foundry` and `arms` | Your endpoint and requested deployments. A direct call names a specific deployment. A router deployment can return a different backend for each prompt. |
| `benchmark.workload` | `sum.jsonl` for this preview, or your reviewed prompt file |
| `benchmark.rate_card` | Rates for your deployments, including the router input markup for routed calls. See `samples/pricing/rate-card-v2.example.yaml`. |
| `benchmark.repetitions` and `benchmark.budget_usd` | Repeats per task and strategy, and a positive spending limit |
| `benchmark.retry.max_retries` | Retries for HTTP `429` or `5xx`, not timeouts or wrong answers. The template sets this to `0`. |

The plan reads its own `arms` and rate card. It does not copy the two catalog candidates, a [model selection](fleet.md) or an [offline experiment](experiments.md).

```bash
cost-router benchmark plan --config .foundry.local.yaml
```

This is still offline. Check the workload, deployments, budget, planned count and `plan_hash`. The initial template uses `run_mode: smoke` and a single `model-router` deployment. It does **not** compare the two direct models above. If the plan is wrong, edit it and preview again.

## Review and approve {#browser-run-screen}

For a paid comparison, complete the [Azure setup](foundry-setup.md) and [run plan](run-plan.md) first. Set `template: false` only after replacing the placeholders. Review the exact plan you intend to fund.

- **Browser:** [Open the local approval screen](dashboard.md#approved-run). Use `cost-router dashboard --live --config .foundry.local.yaml`. Starting the server does not start the run.
- **Terminal:** for a prepared benchmark, set `APPROVED_PLAN_HASH` to the reviewed `sha256:…` value. The following command **sends prompts and can incur charges**.

```bash
cost-router benchmark run --config .foundry.local.yaml \
  --live --approve-plan "$APPROVED_PLAN_HASH"
```

??? info "What a graded benchmark needs"
    The CLI and browser grade code in `run_mode: benchmark` with `benchmark.grader.kind: exec-signals` and a `harness/grade.py` alongside the workload, as in `benchmarks/original-coding/`. The one-line example above has no such grader. Smoke runs are ungraded.

    A benchmark needs a pinned rate card, `benchmark.smoke_authorization_ceiling_usd: null`, a defined evaluation method and a preregistered plan. See the [measurement protocol](measurement-protocol.md). Changing a prompt, deployment, rate or budget changes the plan hash and requires a new review.

??? info "Other preview inputs"
    Instead of `--candidates`, use `--fleet samples/fleet/foundry-5series.fleet.yaml` to estimate the models listed under `ensemble`. `--n` sets the repeat count and `--budget-usd` compares the estimate with a limit.

    For `measure catalog`, explicit paths override `FOUNDRY_FLEET_PATH` and `FOUNDRY_PRICING_PATH` (aliases `COST_ROUTER_FLEET` and `COST_ROUTER_PRICING`). For a local copy of the older price format, start from `samples/pricing/your-tenant.example.yaml`. The older `measure run --live` cannot run an approved plan.

??? example "Verify a finished run and prepare a shareable summary"
    Set `RUN_DIR` to the actual saved directory: `results/cockpit/<run-id>/` for a browser run or `<artifacts.local_root>/run/<run-id>/` for a CLI benchmark.

    ```bash
    cost-router measure replay --run "$RUN_DIR"
    cost-router measure publish --run "$RUN_DIR"
    ```

    Check for `status: PASS` and whether the run is partial. Verification checks the stored data, not the answers. `publish` masks tenant rates and writes JSON under `results/published/`. Review it before sharing. Neither command calls Azure.
