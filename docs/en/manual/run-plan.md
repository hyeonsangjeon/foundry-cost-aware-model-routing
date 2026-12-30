# Review a run before spending

How many prompts will leave your machine, which deployments will receive
them, and how much are you authorizing? `benchmark plan` answers these
questions **without contacting Azure**. A plan is a proposal, not permission
to run it.

## Preview the sample

From the repository root, no credentials or local configuration required:

```bash
cost-router benchmark plan --config foundry.example.yaml
```

Selected lines from the preview:

```text
  live_ready        : no
  run_mode          : smoke
  arms              :
    - router-smoke  (model_router, provider=openai, deployment=model-router)
```

```text
    planned cells   : 3
    worst-case reservation : $0.10 (whole ceiling reserved before dispatch)
```

The sample checks connectivity, not quality. It proposes three prompts:
write `slugify`, summarize a repository as JSON and fix `parse_duration`.
Each would go to `model-router` once. **Three tasks × one strategy × one
repetition = three planned results** (called cells). The backend that would
answer each prompt is not known yet.

The template allows 256 output tokens per request and no retries. Its $0.10
is an authorization ceiling, **not a price estimate**. A ceiling alone is
enough for this preview. Actual CLI execution needs a rate card, even for
`smoke`.

## Choose what to compare

After [setting up Foundry](foundry-setup.md), run `cost-router config init`
once. Edit `.foundry.local.yaml`, not the committed example. The command
will not replace an existing file unless you specify `--force`.

Each entry in `arms` is one strategy tested on the same prompts. The
[older role selector](fleet.md) does not populate this list. Here are two
entries for a comparison like [experiment 12](../lab-notebook/12-router-modes-measured.md).
Replace the deployment names and example versions with verified values.

```yaml
arms:
  - id: router-cost
    kind: model_router
    provider: openai
    requested_model: model-router-cost
    deployment: model-router-cost
    expected:
      format: OpenAI
      name: model-router
      version: "2025-11-18"
      routing_mode: Cost
  - id: direct-premium
    kind: direct
    provider: openai
    requested_model: gpt-5.6-sol
    deployment: gpt-5.6-sol
    expected: {format: OpenAI, name: gpt-5.6-sol, version: "2026-07-09"}
```

| Follow the request | Where to look |
| --- | --- |
| Identify each comparison | Give each `id` and `requested_model` a distinct name. `requested_model` appears as `candidate_model` in the trace. |
| See what Azure receives | `deployment` is the exact request target. `expected` describes the deployment settings to check, not a way to configure them. |
| Find out who answered | A v2 trace can show `grok-4-1-fast-reasoning` under `pricing.resolved_model` for Cost. If the provider omits the model, that field can fall back to the request label. Do not treat a deployment label as proof of the backend. |

## Review the local file

For a graded comparison, switch to `run_mode: benchmark`. Set these fields
under `benchmark` and review their values with the operator:

| Field | Decision to make |
| --- | --- |
| `workload`, `grader` | Review the actual prompts, not just task IDs. For executable checks, use `kind: exec-signals` and a workload with `harness/grade.py` beside it, such as `benchmarks/original-coding/tasks.jsonl`. Otherwise results can be ungraded. |
| `repetitions`, `max_output_tokens`, `retry.max_retries` | Count tasks × strategies × repetitions. A started cell can take 1 to `1 + max_retries` attempts. Include possible retries in the budget. |
| `rate_card`, `budget_usd` | Pin a [v2 rate card](measurement-protocol.md#61-v1-vs-v2) reviewed for the intended dates and models. Set a positive budget and `smoke_authorization_ceiling_usd: null`. |
| `estimand` | State the unit of comparison, how repeats and failures count, the denominator, cost per pass and the paired statistic. This block records the intended analysis, not an automatic check. |
| `preregistration` | Commit the [decision rules](measurement-protocol.md) before seeing results. Record the file's `path`, Git `blob` and `commit`. |

Keep credentials out of YAML. Use Microsoft Entra ID. Verify that exported
settings and `.env` point to the same resource, authentication method and
API version as the plan: the live client reads these separately. Set
`template: false` only after replacing placeholders. Then preview again:

```bash
cost-router doctor --config .foundry.local.yaml
cost-router benchmark plan --config .foundry.local.yaml
```

`live_ready: yes` is not a sign-in check. Confirm the budget, storage location,
privacy settings and permissions before anyone approves the `plan_hash`.
**The CLI checks known priced spend before the next cell.** In-flight calls
or unknown prices can leave costs beyond that subtotal. A local budget
cannot guarantee the final Azure bill.

??? note "What changes the plan hash?"
    `benchmark plan --json` exposes `execution`, `sources` and presentation
    settings. The SHA-256 `plan_hash` covers the normalized `execution` only:
    mode, deployment settings, workload and rate-card fingerprints, budget,
    repetitions, output limit, retries, timeouts, analysis and grading,
    preregistration, seed, privacy and storage. Changing even a comment in
    the rate file can change the hash. Changing the display language cannot.

    Workload, rate-card and preregistration paths are relative to the config.
    Where supported, flags override YAML, then exported values, then defaults.
    Language uses `--locale`, `COST_ROUTER_LOCALE`, `display.locale`, then `en`.
    The plan reduces HTTPS endpoints to `scheme://host[:port]` and rejects
    embedded credentials. Hostnames, resource IDs, deployment names and paths
    can still identify your environment. Remove them before sharing.

    The default read timeout is 90 seconds. `overall_timeout_seconds: 120`
    is hashed but **not enforced as a deadline**. Tasks run in task, repeat,
    then strategy order. `random_seed` does not make Azure replies deterministic.

??? note "Which version of the preregistration is checked?"
    The preview displays the pins. Before a paid CLI benchmark, the runner
    checks that the commit predates the run and `git rev-parse <commit>:<repo-path>`
    equals the declared blob. It checks that Git object, **not** the current
    working copy. Missing pins, missing history or a mismatch block execution.
    If history is missing, restore it; that alone does not prove an edit.

## Stop here unless spending is explicitly approved

Without `--live`, `benchmark run` in benchmark mode and `benchmark smoke`
show a preview and exit with code **2**. Use `benchmark plan` for a successful
offline check. An estimate from `measure run` cannot authorize a live run.

??? warning "Paid CLI benchmark: only after operator approval"
    Use the exact `sha256:…` value the operator reviewed. Repeat any preview
    flags such as `--budget-usd` or `--max-output-tokens` unchanged. This
    command sends prompts to Azure and can incur charges:

    ```bash
    cost-router benchmark run --config .foundry.local.yaml \
      --live --approve-plan 'sha256:<reviewed-hash>'
    ```

    For a separately approved connectivity test use `benchmark smoke` and
    its own reviewed plan. A missing or stale hash stops the CLI before it
    creates the client (exit 1). Review any change and obtain new approval.
    A [local browser run](dashboard.md#approved-run) also needs a bound
    plan and explicit approval. Keep the session URL private.

After a run, compare the approved hash with `manifest.json` under
`results/local/run/<run-id>` or `results/local/smoke/<run-id>`. Keep raw
outputs private. [Replay the snapshot](ledger.md) before using its totals.
