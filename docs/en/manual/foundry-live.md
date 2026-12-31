# Read a saved Model Router response

On July 20, 2026 we sent five prompts to one deployment, `model-router`, and saved which model
answered each one and how many tokens it used. The older `foundry live` command reads that record by
default. Despite its name, it sends nothing to Azure unless you add `--live`.

## Replay the saved calls offline

Run this from the repository root:

```bash
cost-router foundry live --json
```

The command prints a deprecation notice about its configuration to standard error and the JSON to
standard output. These fields from the JSON show where the data came from and how many replies each
model gave:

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

`provider-usage` means the token counts came from Azure's replies. `recorded` and `measured: false`
mean the command reads a saved file, `samples/responses/model-router-usage.sample.json`, and measures
nothing new. The coverage is `null` because we didn't grade the answers.

## The model behind each reply

In the saved file, `resource.router_deployment` is the deployment we called, and `outcomes` lists the
model and token counts from each reply by task ID.

| Task | What the prompt asked for | Model that answered |
| --- | --- | --- |
| `t-0001` | Write `slugify` | `grok-4-1-fast-reasoning` |
| `t-0003` | Fix `parse_duration` | `gpt-5.4` |
| `t-0004` | Plan cursor pagination for `GET /orders` | `gpt-5.4` |
| `t-0005` | Review retry logic | `gpt-5.4` |
| `t-0006` | Write tests for `merge_intervals` | `grok-4-1-fast-reasoning` |

For `t-0003`, the file shows 72 input tokens (0 cached), 140 output tokens and 8 reasoning tokens.
`input` includes cached tokens, and `output` leaves out reasoning. The token counts in
`samples/telemetry/curated-arena-live.sample.jsonl` are estimates, so don't use them in place of
these.

The [four-way ledger](ledger.md) covers the same tasks, but it comes from a different run. Its router
call for `t-0003` used 109 output tokens and 9 reasoning tokens. When you compare records, match the
capture time as well as the task ID.

## What the older commands show

| Command without `--live` | Result |
| --- | --- |
| `cost-router foundry router` | Replays a sample list of model choices that uses placeholder names. Its costs and pass rates are projected. |
| `cost-router foundry live` | Reads the saved models and token counts. `--recorded <file>` selects a different saved file. |
| `cost-router foundry arena` | Previews the [four roles](fleet.md) and exits with code 2. It doesn't replay the four-way report. |

These commands calculate cost from a v1 rate card, which is also the format `--pricing` expects. A v1
card has no rate for the markup that Model Router charges on input tokens, so the router cost they
show is incomplete. **Don't report it as the full cost** or use it for a savings claim. For a new
comparison, use a [v2 rate card](measurement-protocol.md#61-v1-vs-v2).

??? note "The four-way run from the same day"
    We saved `samples/responses/foundry-arena-measured.json` at 16:33 UTC on July 20, 2026. The
    router-only record above came later, at 23:22 UTC. The four-way run sent the same five prompts and
    capped the output at 3,000 tokens. Its router replies came from the same mix of models but had
    different token counts. In the table, costs are totals for the five tasks and latencies are means.

    | Where each task went | Cost at the rates we used | Mean latency |
    | --- | ---: | ---: |
    | `gpt-5.4-nano` | $0.001191 | 9,078.7 ms |
    | `gpt-5.4` | $0.015368 | 4,112.1 ms |
    | nano, mini and `gpt-5.4` in parallel | $0.022046 | 8,325.4 ms |
    | `model-router` | Incomplete | 12,182.4 ms |

    We didn't grade any of these answers. The parallel cost covers all three calls, and the run kept
    the answer from the last model in the list, `gpt-5.4`.

??? note "How the adapter reads usage and grades"
    For a live call, the adapter behind these commands (`AzureModelRouterClient`) sends a Chat
    Completions request with the deployment in `model`. When a reply is saved, a trailing
    `-YYYY-MM-DD` is removed from the model name. For a replay, `RecordedRouterClient` reads the saved
    replies instead.

    In Python, `measured_router_summary` sets `measured: true` only when there is at least one reply
    and every reply came from a live call. `model_aliases` can map a model name to the name used in
    the rate card or the saved checks. If you pass a `grader`, the adapter checks the answers with
    it. Without one, the result is labeled `offline-projection` when there are offline checks for the
    model that answered and `ungraded` when there are none. `--synth` only changes where the checks
    come from, so a live command still costs money.

    `--store results/local/metrics.jsonl` adds a summary of the run to the
    [metrics history](metrics.md). The history can show an ungraded result as `cov=0.0%`, so keep the
    saved replies as your evidence.

## Keyless access for an existing integration {#1-bis-microsoft-entra-idkeyless}

The replay above doesn't need a sign-in. If you maintain an integration that makes live calls, follow
[Foundry setup](foundry-setup.md) and set `AZURE_AI_FOUNDRY_AUTH=entra`. The calls then use
Microsoft Entra ID instead of an API key. `cost-router foundry status` reads only local settings, so
it can't confirm that you have access.

??? note "Environment variables and what to remove before sharing"
    The adapter reads `.env`, or the file you name with `--env-file <path>`. Values you've exported in
    the shell take precedence. It uses `AZURE_AI_FOUNDRY_ENDPOINT`, `AZURE_AI_FOUNDRY_MODEL_ROUTER`
    and `AZURE_AI_FOUNDRY_API_VERSION`, and it also accepts the generic names
    `AZURE_OPENAI_ENDPOINT`, `AZURE_MODEL_ROUTER_DEPLOYMENT` and `AZURE_OPENAI_API_VERSION`.
    `AZURE_AI_FOUNDRY_TOKEN_SCOPE` defaults to `https://cognitiveservices.azure.com/.default`.

    Before you share status output, remove secrets, hostnames, and resource and deployment
    identifiers. Even masked settings can show the host and the last four characters of a key or
    connection string.

??? warning "Saving new replies with the older command (billable, needs explicit approval)"
    The older commands don't require `--approve-plan`, so get explicit approval from the operator for
    the prompts, the deployment and the spend before you start. The first command below sends five
    billable prompts to Azure. The second reads the new private file offline. Save to a new path, and
    never overwrite the published sample.

    ```bash
    cost-router foundry live --live \
      --workload samples/telemetry/curated-arena-live.sample.jsonl \
      --capture results/local/router-usage.json
    cost-router foundry live --recorded results/local/router-usage.json
    ```

    Without `--live`, `--capture` exits with code 2 and writes nothing. The new file says
    `captured_from: live`, but each entry in it is labeled `recorded`. Keep the file private, because
    its metadata can identify the account and resource group.

## Building it with the Foundry API {#foundry-api}

The code below turns the `usage` in a reply into the four counts a rate card needs: `input`, `cached`,
`output` and `reasoning`. GPT models include reasoning in `completion_tokens`, so the code subtracts it.
For `t-0003`, 148 completion tokens minus 8 for reasoning left 140 for `output`. Rate cards have
separate rates for output and reasoning, so without the subtraction the reasoning tokens would be
counted twice. [Grok reports reasoning separately](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/partner-models/grok/capabilities/reasoning),
so the code subtracts nothing for Grok.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:tokens"
```

```bash
python samples/foundry/first_call.py --task clamp-reading          # free, on the stand-in server
python samples/foundry/first_call.py --task clamp-reading --live   # calls your Azure deployment (billed)
```

```text
requested: model-router
answered:  gpt-5.4-2026-03-05
tokens:    {'input': 172, 'cached': 0, 'output': 93, 'reasoning': 640}
```

A small stand-in server on your own machine made up the four numbers after `tokens`, so they say
nothing about real usage. Both Grok replies in the saved file have an `output` of 0, because the
adapter that saved them subtracted the reasoning tokens from Grok's counts too.
[Experiment 09](../lab-notebook/09-live-routing-proof.md#zero-output-tokens-and-a-missing-router-charge)
has the details.

The code is in [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py),
and [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)
sends the request. [Foundry API sample code](foundry-samples.md) shows how to install and run them.

For a new measurement, [preview a run plan and review its budget](run-plan.md) instead of using
`foundry live --live` or this sample.
