# Prepare Foundry access

You need **no Azure resources** to [explore the experiments](../lab-notebook/index.md)
or [verify a recording](ledger.md). For a new request to Model Router, start
with one router deployment and a Microsoft Entra ID identity. Add other
deployments only for the comparisons you intend to make.

## Check the template offline

With `cost-router` installed, run this from the repository root. It reads
local files and checks dependencies. It does not sign in or send a prompt.

```bash
cost-router doctor --config foundry.example.yaml
```

Look for these lines:

```text
token_acquired = false
data_plane_rbac_verified = unknown
deployment_config_verified = unknown
```

`unknown` means **not verified**. An unfilled endpoint or missing optional
package can also produce exit code 1. Neither is evidence of a bad password.
If you just want to see what would run, [preview the plan](run-plan.md).

## Decide what to deploy {#6-per-experiment}

| Goal | What you need |
| --- | --- |
| Reproduce the offline comparisons in experiments 01–08 | Local data only. Names like `mini-fast` and `balanced-pro` are placeholders, not deployment requests. |
| Try a single routing mode | One Azure Model Router deployment, for example `model-router`. |
| Compare routing modes with a fixed model as in experiments 11–13 | Three router deployments with different settings, plus one direct deployment, `gpt-5.6-sol` in the recorded example. |
| Repeat the older four-way comparison | A router and the direct deployments for the [selected roles](fleet.md). Reading the recordings in experiments 09–10 is free. |

### Does the selected model need its own deployment? {#5-selection}

No. In [experiment 12](../lab-notebook/12-router-modes-measured.md) the client
requested `model-router-cost` in **Cost** mode. The service reported
`grok-4-1-fast-reasoning` on all 68 graded responses. That did not require
the client to deploy Grok. A direct comparison with Grok would.

The other two router deployments were `model-router` (**Balanced**) and
`model-router-quality` (**Quality**). **The name does not set the mode.**
Check the settings and available models in Azure. Record the model version,
mode and any restricted model list before comparing them.

### What changes if I call several models? {#4-fanout}

Sending a prompt directly to nano, mini and `gpt-5.4` needs three deployments
and costs three calls even if you keep only one answer. It is different from
asking one router to choose. Include all calls in the budget.

## Prepare the resource and identity

Use an approved subscription and region. Check model availability, versions
and quota first. `cost-router` does not create resources.

1. On Python 3.11 or 3.12, install the optional clients with
   `python -m pip install -e '.[foundry]'`. The offline examples do not need them.
2. Ask an administrator to grant the calling identity **Cognitive Services
   OpenAI User** on the resource. Contributor alone does not grant inference.
   Reading deployment settings also requires management-plane read access.
3. Use `az login` for a local Microsoft Entra session or a managed identity
   in Azure. Keep local key authentication disabled. Do not put tokens or
   API keys in configuration files.

??? warning "Administrator only: inspect or create Azure resources"
    These commands contact Azure. Obtain explicit approval before provisioning,
    changing roles or incurring costs. Replace the placeholders privately.
    Reuse an existing resource when possible. If one is needed, create a
    Foundry resource (`AIServices`, `S0`) with a custom subdomain in the
    approved group and disable local authentication.

    ```bash
    RG='<resource-group>'
    ACCOUNT='<resource-name>'
    az account show --query name -o tsv
    az cognitiveservices account list-models -g "$RG" -n "$ACCOUNT" -o table
    az cognitiveservices account deployment list -g "$RG" -n "$ACCOUNT" -o table
    ```

    Example for a **new** deployment. Use the version, SKU and capacity
    approved for the region, then verify the routing mode in the portal.

    ```bash
    az cognitiveservices account deployment create -g "$RG" -n "$ACCOUNT" \
      --deployment-name model-router --model-format OpenAI \
      --model-name model-router --model-version '<available-version>' \
      --sku-name '<approved-sku>' --sku-capacity '<capacity>'
    az role assignment create --assignee-object-id '<caller-object-id>' \
      --assignee-principal-type User --role 'Cognitive Services OpenAI User' \
      --scope '<resource-id>'
    ```

    Use `ServicePrincipal` instead of `User` for a managed identity. Allow a
    few minutes for changes to propagate. Do not publish command output.

## Match the plan to the client {#7-code}

Run `cost-router config init` once to create `.foundry.local.yaml`. Keep
the template's other fields and edit these settings. Use the **resource**
HTTPS endpoint, not a project URL or a path to an individual deployment.

```yaml
foundry:
  auth: entra
  endpoint_kind: azure_openai
  azure_openai_endpoint: https://<resource>.openai.azure.com/
  api_version: "2024-10-21"
```

Set `arms[].deployment` to each exact Azure deployment name. For the
optional deployment check, set `foundry.deployment_evidence.management_resource_id`
to the private Azure resource ID. Leave `template: true` until the plan is ready.

The plan preview reads YAML, **not** `.env`. The live CLI client also reads
environment variables. Match the host, authentication and API version in
your private `.env`. Check exported variables too: they override `.env`.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
AZURE_AI_FOUNDRY_AUTH=entra
AZURE_AI_FOUNDRY_API_VERSION=2024-10-21
```

`cost-router foundry status` shows local configuration only. Even
`credentialed: yes` is not proof of a valid token. Keep both files out of
Git. Before sharing diagnostics, remove hosts, IDs, deployment names,
query strings, key fragments and private rates.

??? note "Optional: check access online without sending prompts"
    With permission to contact Azure, run
    `cost-router doctor --config .foundry.local.yaml --check-identity`.
    The checks are read-only. Look for three separate results:

    | Check | What it tests |
    | --- | --- |
    | `token_acquired` | Can the identity obtain a Microsoft Entra token? |
    | `data_plane_rbac_verified` | Can it read the models endpoint? This is not an inference test. |
    | `deployment_config_verified` | Do the router mode or direct model name and version match the plan? |

    Deployment checks use the management API `2026-07-15-preview`, not the
    inference API above. A router without an expected mode defaults to Balanced
    for this check. Resolve any `unknown` before relying on the comparison.

## Optional: supply reference documents {#2-kb}

The included experiments do not require a search index. If your own prompts
need documents, budget separately for Azure AI Search, embeddings and the
extra input tokens. The runner does not retrieve documents or add those
service charges to the inference cost.

### Keep the same context for each model {#3-system-prompt}

1. With approval, split authorized documents into passages and embed them.
   Match the index to the embedding size (`text-embedding-3-large` defaults
   to 3,072 dimensions). Store `id`, `content` and `contentVector`. If Search
   calls the embedding resource, grant its managed identity scoped access.
2. Embed the question, retrieve the permitted passages and keep their source
   references. Save the same context for every strategy and repetition.
3. Put that context and the output requirements in the task's `system_prompt`
   or, in the [older adapter](foundry-live.md), `ArenaTask.system`. Review
   what will leave the machine before approving any paid call.

[Preview your run plan](run-plan.md) to check the prompts, deployments and
budget before authorizing inference.
