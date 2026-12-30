# Read a saved Model Router response

Five prompts went to one deployment, `model-router`. **Which models answered?**
The older `foundry live` command reads the saved responses by default.
Despite its name, it sends nothing unless you add `--live`.

## Replay the five prompts offline

From the repository root, run:

```bash
cost-router foundry live --json
```

The configuration deprecation notice goes to standard error. These fields
from the JSON on standard output describe the source and the model counts:

```json
{
  "coverage": null,
  "labels": {
    "coverage_basis": "ungraded",
    "coverage_measured": false,
    "measured": false,
    "provenance": "recorded",
    "spend_source": "provider-usage"
  },
  "model_counts": {
    "gpt-5.4": 3,
    "grok-4-1-fast-reasoning": 2
  }
}
```

`provider-usage` tells you where the tokens came from. `recorded` and
`measured: false` tell you what happened **now**: the adapter read the
2026-07-20 capture in `samples/responses/model-router-usage.sample.json`.
It did not make a fresh measurement. `null` means no one graded the answers.

## Match a task to its backend

The request used the deployment in `resource.router_deployment`. The reply's
model and token counts are under `outcomes` by task ID.

| Task | What the prompt asked for | Model returned by `model-router` |
| --- | --- | --- |
| `t-0001` | Write `slugify` | `grok-4-1-fast-reasoning` |
| `t-0003` | Fix `parse_duration` | `gpt-5.4` |
| `t-0004` | Plan cursor pagination for `GET /orders` | `gpt-5.4` |
| `t-0005` | Review retry logic | `gpt-5.4` |
| `t-0006` | Write tests for `merge_intervals` | `grok-4-1-fast-reasoning` |

For `t-0003`, the provider reported **72 input tokens** (0 cached), **140
output tokens** and **8 reasoning tokens**. Here, `input` includes cached
tokens and `output` excludes reasoning. Do not substitute the estimates from
`samples/telemetry/curated-arena-live.sample.jsonl`.

The [four-way ledger](ledger.md) covers the same tasks in a **different run**.
For example, that router call for `t-0003` used 109 output and 9 reasoning
tokens. Match the capture time as well as the task ID.

## Know what each older command can tell you

| Command without `--live` | Result |
| --- | --- |
| `cost-router foundry router` | Replays choices only. Costs and pass rates are projections. |
| `cost-router foundry live` | Reads the captured models and usage. `--recorded <file>` selects another capture. |
| `cost-router foundry arena` | Previews the [four roles](fleet.md) and exits with code 2. It does not replay the four-way report. |

The old `--pricing` option uses a v1 table, which leaves out the Model Router
input markup. **Do not report the displayed router amount as a complete cost
or use it for a savings claim.** Use [v2 pricing](measurement-protocol.md#61-v1-vs-v2)
for a new comparison.

??? note "The other capture: four strategies, five prompts"
    `samples/responses/foundry-arena-measured.json` was recorded at 16:33 UTC
    on 2026-07-20, before the 23:22 UTC router-only sample. The output cap
    was 3,000 tokens. The router returned the same mix of models, but the
    token counts differ. These are totals over five tasks and mean latencies.

    | Requests per task | Cost at the recorded rates | Mean latency |
    | --- | ---: | ---: |
    | `gpt-5.4-nano` | $0.001191 | 9,078.7 ms |
    | `gpt-5.4` | $0.015368 | 4,112.1 ms |
    | nano, mini and `gpt-5.4` in parallel | $0.022046 | 8,325.4 ms |
    | `model-router` | Incomplete | 12,182.4 ms |

    No quality grades were collected. The parallel group paid for all three
    calls and kept the last configured model, `gpt-5.4`.

??? note "How the adapter reads usage and grades"
    `AzureModelRouterClient` sends Chat Completions with the deployment in
    `model`. The capture removes a trailing `-YYYY-MM-DD` from the returned
    model name. `RecordedRouterClient` reads those saved outcomes instead.

    In Python, `measured_router_summary` sets `measured: true` only for a
    nonempty set of entirely live responses. `model_aliases` can map a model
    name to a pricing or signal key. With a `grader`, the adapter checks the
    answers; without one, matching offline checks yield `offline-projection`
    and no matches yield `ungraded`. `--synth` changes the checks, not whether
    a live command spends money.

    `--store results/local/metrics.jsonl` appends an aggregate to
    [metrics history](metrics.md). The old summary format can show an
    ungraded result as `cov=0.0%`. Keep the capture for the actual evidence.

## Keyless access for an existing integration {#1-bis-microsoft-entra-idkeyless}

No sign-in is needed for the replay above. If maintaining a live integration,
follow [Foundry setup](foundry-setup.md) and set `AZURE_AI_FOUNDRY_AUTH=entra`
to use Microsoft Entra ID, not an API key. `cost-router foundry status` reads
local settings only; it cannot confirm access.

??? note "Environment names and privacy"
    The adapter reads `.env` or `--env-file <path>`. Exported values take
    precedence. Use `AZURE_AI_FOUNDRY_ENDPOINT`, `AZURE_AI_FOUNDRY_MODEL_ROUTER`
    and `AZURE_AI_FOUNDRY_API_VERSION`. Their older aliases are
    `AZURE_OPENAI_ENDPOINT`, `AZURE_MODEL_ROUTER_DEPLOYMENT` and
    `AZURE_OPENAI_API_VERSION`. The default `AZURE_AI_FOUNDRY_TOKEN_SCOPE`
    is `https://cognitiveservices.azure.com/.default`.

    Remove secrets, hostnames, resource and deployment identifiers before
    sharing status output. Masked settings can still expose the host and the
    last four characters of a key or connection string.

??? warning "Only for an explicitly approved, billable legacy capture"
    The older commands do **not** require `--approve-plan`. Get explicit
    operator approval for the prompts, deployment and spend first. The
    first command below sends five prompts to Azure. The second reads the
    new private capture offline. Use a new path, never the published sample.

    ```bash
    cost-router foundry live --live \
      --workload samples/telemetry/curated-arena-live.sample.jsonl \
      --capture results/local/router-usage.json
    cost-router foundry live --recorded results/local/router-usage.json
    ```

    Without `--live`, `--capture` exits with code 2 and writes nothing.
    A new file says `captured_from: live` but its entries are `recorded`.
    Keep it private: the metadata can identify the account and resource group.

For a new measurement, [preview a plan and review its budget](run-plan.md)
instead of using the older capture command.
