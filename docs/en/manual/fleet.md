# Assign models to roles

Which deployments would receive the same prompt? A **fleet** is the local
list used by the older four-way comparison. Assign the small model, premium
model, parallel candidates and router here. For a new benchmark, set `arms`
in the [run plan](run-plan.md) instead. It does not import this file.

## Count the requests before picking models

Read the sample from the repository root. This command neither discovers
deployments in Azure nor sends prompts.

```bash
cost-router models show --fleet samples/fleet/foundry-5series.fleet.yaml
```

```text
  current slate
    router (main)     : model-router  ->  model-router
    cheapest          : gpt-5.4-nano  ->  gpt-5.4-nano
    premium           : gpt-5.4  ->  gpt-5.4
    ensemble / fan-out: gpt-5.4-nano + gpt-5.4-mini + gpt-5.4
```

| Role | What happens for one prompt | Requests |
| --- | --- | ---: |
| `cheapest` | Send directly to `gpt-5.4-nano`. You assign the role; the tool does not search prices. | 1 |
| `premium` | Send directly to `gpt-5.4` for a fixed comparison. | 1 |
| `ensemble` | Call nano, mini and `gpt-5.4` in parallel. Count all three costs and the slowest latency. This adapter keeps the **last model listed** (`gpt-5.4`), not the best graded answer. | 3 |
| `router` | Ask `model-router` once. Only the response tells you the backend, for example `grok-4-1-fast-reasoning`. | 1 |

That is **six requests per prompt**, not four. The five prompts in
[the recorded comparison](../lab-notebook/10-measured-ledger.md) took 30 calls.
The direct calls were not reused for the parallel group. The report has no
quality grades, and its router price lacks the input markup.

## Match catalog names to deployments

In the output above, the left side of `->` is the local `name`; the right
side is the Azure `deployment`. They can differ. For example, change one
entry in a private copy of the sample:

```yaml
models:
  - name: gpt-5.4-nano
    deployment: nano-demo
    tier: small
    provider: openai
```

Leave `roles.cheapest: gpt-5.4-nano` in the copy. The client will target
`nano-demo`. Check the model reported in the response against your rates;
`tier` is just a label. A router returning Grok does not require a separate
Grok deployment in your catalog.

## Save a local selection

This example removes nano from the parallel group. It writes
`.foundry-fleet.local.yaml`, **overwriting any previous selection**. Use `--out`
for a different path. The second command reads back that exact file.

```bash
cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
  --router model-router --cheapest gpt-5.4-nano --premium gpt-5.4 \
  --ensemble gpt-5.4-mini,gpt-5.4
cost-router models show --fleet .foundry-fleet.local.yaml --json
```

Expect `valid: true` and two deployments under `slate.ensemble`. `roles`
contains catalog names; `slate` contains request targets. The preview is free.
**Do not run the printed `--live` command without explicit spending approval.**
It is a separate, billable command, with no plan-hash check.

??? note "Pick interactively or diagnose a missing model"
    `cost-router models list` shows the catalog and the configured provider for
    each model. `credentialed` indicates local configuration, not authorization.
    In `cost-router models select`, enter a number or name, or leave a role
    blank to keep it. Use commas for multiple candidates.

    A saved file is not selected automatically. Lookup order is `--fleet`,
    `FOUNDRY_FLEET_PATH`, `COST_ROUTER_FLEET`, the bundled sample, then built-in
    defaults. `models show --json` lists errors such as duplicate catalog names,
    roles assigned to unknown models or an empty candidate list.

    ```python
    from router.fleet import FleetRegistry

    fleet = FleetRegistry.resolve("samples/fleet/foundry-5series.fleet.yaml")
    changed = fleet.with_roles(ensemble=["gpt-5.4-mini", "gpt-5.4"])
    print(changed.slate().ensemble)  # ('gpt-5.4-mini', 'gpt-5.4')
    ```

??? note "One deployment or multiple providers?"
    `samples/fleet/single-deployment.example.yaml` points all four roles at
    `gpt-4o`. This still means four requests per prompt. It can test a connection
    but cannot compare models.

    `samples/fleet/foundry-ext-full.fleet.yaml` has 12 entries including
    `model-router` and `gpt-5.6-sol`. The default `provider: openai` uses Azure
    OpenAI Chat Completions. Seven entries use `provider: foundry`, the older
    partner model connector at `https://<resource>.services.ai.azure.com/models`
    (`AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT`, Microsoft Entra ID).

    The `azure-ai-inference` SDK has a retirement date of 2026-08-26.
    `assert_provider_benchmark_safe` blocks this connector for benchmarks and
    publishable measurements. Treat it as a legacy connectivity option only.
    The partner rates in `samples/pricing/foundry-ext-full.yaml` are illustrative.

If the local dashboard shows `recorded_fleet`, the numbers describe the old
recording, **not your selection**. [Read the recorded responses](foundry-live.md)
or [preview a new benchmark](run-plan.md).
