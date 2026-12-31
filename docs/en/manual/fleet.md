# Assign models to roles

The older four-way comparison from experiment 10 sends each prompt to a small model, a premium
model, a router and a group of candidates called in parallel. A fleet is the local file that says
which deployment fills each of those roles. The benchmark commands don't read this file, so for a new
benchmark set `arms` in the [run plan](run-plan.md).

## Requests per prompt

Run this from the repository root to print the roles in the sample file. The command doesn't look up
deployments in Azure or send any prompts.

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
| `cheapest` | Goes directly to `gpt-5.4-nano`. You assign the model yourself, because the tool doesn't search prices. | 1 |
| `premium` | Always goes directly to `gpt-5.4`, so you have a fixed point of comparison. | 1 |
| `ensemble` | Goes to nano, mini and `gpt-5.4` in parallel. The cost is the total of all three calls, and the latency is that of the slowest one. The tool doesn't grade the answers and keeps the one from the last model listed (`gpt-5.4`). | 3 |
| `router` | Goes to `model-router` once. The reply names the model that answered, for example `grok-4-1-fast-reasoning`. | 1 |

That adds up to six requests per prompt. The parallel group makes its own calls to nano and
`gpt-5.4`, so each of those gets the prompt twice. In our
[saved comparison](../lab-notebook/10-measured-ledger.md), five prompts took 30 calls. We didn't
grade those answers, and the router cost in that report leaves out the markup that Model Router
charges on input tokens.

## Catalog names and deployment names

The models listed in a fleet file are its catalog. In the output above, the catalog `name` is on the
left of `->` and the Azure `deployment` is on the right. The two can be different. In a private copy
of the sample, for example, you could change one entry to this:

```yaml
models:
  - name: gpt-5.4-nano
    deployment: nano-demo
    tier: small
    provider: openai
```

Leave `roles.cheapest: gpt-5.4-nano` as it is in the copy, and the client sends that role's requests
to `nano-demo`. The cost is calculated at the rate for the model named in the reply, so make sure
your rate card lists that model. `tier` is only a label. The router can answer with Grok even if your
catalog has no Grok deployment.

## Save a local selection

This example takes nano out of the parallel group. The first command writes
`.foundry-fleet.local.yaml` and **overwrites any selection already saved there**. Add `--out` to use
a different path. The second command reads the saved file back.

```bash
cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
  --router model-router --cheapest gpt-5.4-nano --premium gpt-5.4 \
  --ensemble gpt-5.4-mini,gpt-5.4
cost-router models show --fleet .foundry-fleet.local.yaml --json
```

The result should show `valid: true` and two deployments under `slate.ensemble`. `roles` holds the
catalog names, and `slate` holds the deployments that would receive requests. Both commands are free.

The first command also prints a `--live` command that runs the comparison on Azure. That one is
billable and doesn't check a plan hash, so **don't run it without explicit spending approval**.

??? note "Picking models interactively and checking for errors"
    `cost-router models list` shows the catalog and the provider configured for each model. Its
    `credentialed` value only shows that local settings are in place, and you may still lack
    permission to call the models. In `cost-router models select`, enter a number or a name for each
    role, or leave it blank to keep the current model. Separate several candidates with commas.

    A saved file is used only if you point to it. The tool looks for `--fleet` first, then
    `FOUNDRY_FLEET_PATH`, `COST_ROUTER_FLEET`, the bundled sample and finally its built-in defaults.
    `models show --json` lists errors such as duplicate catalog names, roles assigned to unknown
    models or an empty candidate list.

    ```python
    from router.fleet import FleetRegistry

    fleet = FleetRegistry.resolve("samples/fleet/foundry-5series.fleet.yaml")
    changed = fleet.with_roles(ensemble=["gpt-5.4-mini", "gpt-5.4"])
    print(changed.slate().ensemble)  # ('gpt-5.4-mini', 'gpt-5.4')
    ```

??? note "One deployment for every role, or several providers"
    `samples/fleet/single-deployment.example.yaml` points all four roles at `gpt-4o`. Each prompt
    still takes four requests. You can test a connection this way, but you can't compare models.

    `samples/fleet/foundry-ext-full.fleet.yaml` has 12 entries, including `model-router` and
    `gpt-5.6-sol`. The default `provider: openai` uses Azure OpenAI Chat Completions. Seven entries
    use `provider: foundry`, an older connector for partner models. It uses the same Microsoft Entra
    ID identity and calls `https://<resource>.services.ai.azure.com/models`. You can set a different
    address with `AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT`.

    That connector depends on the `azure-ai-inference` SDK, which has a retirement date of August 26,
    2026. `assert_provider_benchmark_safe` blocks it in benchmarks and in measurements meant for
    publication, so use it only to check an existing connection. The partner rates in
    `samples/pricing/foundry-ext-full.yaml` are illustrative.

You can also pick roles in the local dashboard, but the comparison it shows always comes from the run
we saved for experiment 10. The server's JSON lists that run's deployments under `recorded_fleet`.
From here you can [read the saved replies](foundry-live.md) or
[preview a new benchmark](run-plan.md).

## Building it with the Foundry API {#foundry-api}

This sample takes the four roles as command-line options instead of reading a fleet file. It runs one task
from experiments 11–13 separately for each role. Unlike the saved comparison from experiment 10, it grades
every answer with the task's tests, and its router cost includes the markup that Model Router charges on
input tokens.

| Role | Where you name its deployment | Row in the output |
| --- | --- | --- |
| `cheapest` | First name in `--candidates` | `cheapest only` |
| `premium` | Last name in `--candidates` | `premium only` |
| `ensemble` | Every name in `--candidates` | `all in parallel` |
| `router` | `--router` | `Model Router` |

```bash
# Free, on the stand-in server (same roles as the sample fleet file)
python samples/foundry/compare_approaches.py \
  --candidates gpt-5.4-nano,gpt-5.4-mini,gpt-5.4 --router model-router

# Makes up to 9 calls to your Azure deployments (billed)
python samples/foundry/compare_approaches.py --live \
  --candidates nano-demo,mini-demo,premium-demo --router router-demo
```

```text title="Output from the stand-in server"
approach         passed  all calls      wait  deployments called
cheapest only    no      $0.000148    0.12 s  gpt-5.4-nano
premium only     yes     $0.017252    0.20 s  gpt-5.4
all in parallel  yes     $0.017913    0.20 s  gpt-5.4-nano, gpt-5.4-mini, gpt-5.4
try in order     yes     $0.000660    0.26 s  gpt-5.4-nano, gpt-5.4-mini
Model Router     yes     $0.000437    0.20 s  model-router (grok-4-1-fast-reasoning answered)
```

The deployment names in the `--live` command are examples. Replace them with deployments on your own
resource, and list the candidates from cheapest to most expensive. The first name always becomes
`cheapest`, the last becomes `premium`, and the parallel group includes them all. To leave nano out of
that group and still use it as `cheapest`, as in the selection you saved above, you need a fleet file.

`try in order` isn't one of the four roles. It's a fifth approach that calls the same candidates one at a
time and stops at the first pass. With three candidates, the roles take six calls and this approach adds
up to three more. A stand-in server on your own machine makes up the answers, token counts and waits, so
you can't use this output to compare models.

??? example "The code that calls the deployments you name"
    ```python title="samples/foundry/compare_approaches.py"
    --8<-- "samples/foundry/compare_approaches.py:approaches"
    ```

The full file is [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py),
and [Comparing four approaches on one task](head-to-head.md#foundry-api) explains the columns in its
output. The script that creates the deployments is in
[Foundry API sample code](foundry-samples.md#setup) with the other samples.
