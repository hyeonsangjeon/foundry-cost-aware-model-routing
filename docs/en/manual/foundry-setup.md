# Prepare Foundry access

You can [look through the experiments](../lab-notebook/index.md) or
[verify a saved record](ledger.md) without any Azure resources. To send your own requests to Model
Router, start with one router deployment and a Microsoft Entra ID identity. Add other deployments
only when a comparison needs them.

## Check the template offline

With `cost-router` installed, run this from the repository root. It reads local files and checks
dependencies without signing in or sending a prompt.

```bash
cost-router doctor --config foundry.example.yaml
```

The output ends with these three lines:

```text
token_acquired = false
data_plane_rbac_verified = unknown
deployment_config_verified = unknown
```

This command never asks for a token, so `token_acquired` is false. `unknown` means that item hasn't
been verified. You'll usually get exit code 1 as well, because the template's endpoint is a
placeholder and the optional Azure packages may not be installed. None of this means your sign-in
failed. If you only want to see what would run, [preview the plan](run-plan.md).

## Deployments for each goal {#6-per-experiment}

| Goal | What you need |
| --- | --- |
| Reproduce the offline comparisons in experiments 01–08 | Local data only. Names like `mini-fast` and `balanced-pro` are placeholders, so there's nothing to deploy. |
| Try a single routing mode | One Azure Model Router deployment, for example `model-router`. |
| Compare routing modes with a fixed model as in experiments 11–13 | Three router deployments with different settings and one deployment to call directly. We used `gpt-5.6-sol` for the direct calls. |
| Repeat the older four-way comparison from experiment 10 | A router deployment and the direct deployments for the [roles you assign](fleet.md). Reading the saved results of experiments 09–10 is free. |

### When a model needs its own deployment {#5-selection}

In [experiment 12](../lab-notebook/12-router-modes-measured.md) we sent requests to
`model-router-cost`, a router deployment in Cost mode, and all 68 graded replies came from
`grok-4-1-fast-reasoning`. The router can answer with a model you haven't deployed yourself, except for
Claude models, which need their own deployment. You need a Grok deployment only if you want to call Grok
directly for a comparison.

Our other two router deployments were `model-router` in Balanced mode and `model-router-quality` in
Quality mode. The name of a deployment doesn't set its mode, so check the mode and the available
models in Azure. Before you compare deployments, write down each one's model version, its mode and
any restriction on the models it can use.

### Calling several models directly {#4-fanout}

Sending a prompt directly to the nano, mini and full-size versions of `gpt-5.4` takes three
deployments, and you pay for three calls even if you keep only one answer. Budget for all three. With
a router, you send one request and it chooses the model.

## Prepare the resource and identity

`cost-router` doesn't create Azure resources for you. Use an approved subscription and region, and
check first which models and versions are available there and how much quota you have.

1. On Python 3.11 or 3.12, install the optional packages that call Azure with
   `python -m pip install -e '.[foundry]'`. The offline examples work without them.
2. Ask an administrator to assign the **Cognitive Services OpenAI User** role on the resource to the
   identity that makes the calls. The Contributor role alone doesn't allow inference. To read
   deployment settings, the identity also needs read access to the management plane.
3. On your own machine, sign in to Microsoft Entra ID with `az login`. For code that runs in Azure,
   use a managed identity. Keep local key authentication disabled, and don't put tokens or API keys
   in configuration files.

??? warning "Inspecting or creating Azure resources (administrators only)"
    These commands contact Azure. Get explicit approval before you create resources, change roles or
    incur costs. Fill in the placeholders in a private copy, and reuse an existing resource when you
    can. If you need a new one, create a Foundry resource (`AIServices`, `S0`) with a custom
    subdomain in the approved resource group and disable local authentication.

    ```bash
    RG='<resource-group>'
    ACCOUNT='<resource-name>'
    az account show --query name -o tsv
    az cognitiveservices account list-models -g "$RG" -n "$ACCOUNT" -o table
    az cognitiveservices account deployment list -g "$RG" -n "$ACCOUNT" -o table
    ```

    The next example creates a new deployment and gives the caller the role from step 2. Use the
    version, SKU and capacity approved for the region, then check the routing mode in the portal.

    ```bash
    az cognitiveservices account deployment create -g "$RG" -n "$ACCOUNT" \
      --deployment-name model-router --model-format OpenAI \
      --model-name model-router --model-version '<available-version>' \
      --sku-name '<approved-sku>' --sku-capacity '<capacity>'
    az role assignment create --assignee-object-id '<caller-object-id>' \
      --assignee-principal-type User --role 'Cognitive Services OpenAI User' \
      --scope '<resource-id>'
    ```

    For a managed identity, use `ServicePrincipal` instead of `User`. Changes can take a few minutes
    to propagate. Don't publish the output of these commands.

## Give the plan and the client the same settings {#7-code}

`cost-router config init` creates `.foundry.local.yaml`, the file that holds your run plan. Run it
once, then edit the settings below and keep the template's other fields. The endpoint is the HTTPS
address of the resource, not a project URL or the path to an individual deployment.

```yaml
foundry:
  auth: entra
  endpoint_kind: azure_openai
  azure_openai_endpoint: https://<resource>.openai.azure.com/
  api_version: "2024-10-21"
```

For each arm of the comparison, set `arms[].deployment` to the exact Azure deployment name. If you
plan to run the optional deployment check, put the Azure resource ID in
`foundry.deployment_evidence.management_resource_id` and keep it private. Leave `template: true`
until the plan is ready.

The plan preview reads this YAML, not `.env`. The CLI client that makes live calls takes its host,
authentication and API version from environment variables, so set the same values in your private
`.env`. Check your exported variables too, because they override `.env`.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
AZURE_AI_FOUNDRY_AUTH=entra
AZURE_AI_FOUNDRY_API_VERSION=2024-10-21
```

`cost-router foundry status` shows local configuration only. Even `credentialed: yes` doesn't prove
that you have a valid token. Keep `.foundry.local.yaml` and `.env` out of Git. Before you share
diagnostics, remove hosts, IDs, deployment names, query strings, key fragments and private rates.

??? note "Optional access check that sends no prompts"
    If you have permission to contact Azure, run
    `cost-router doctor --config .foundry.local.yaml --check-identity`. The checks are read-only and
    report three separate results:

    | Check | What it tests |
    | --- | --- |
    | `token_acquired` | Whether the identity can get a Microsoft Entra token. |
    | `data_plane_rbac_verified` | Whether the identity can read the models endpoint. This doesn't test inference. |
    | `deployment_config_verified` | Whether the router mode, or the direct model's name and version, matches the plan. |

    The deployment check uses version `2026-07-15-preview` of the management API, which is separate
    from the inference API version in the YAML. If the plan doesn't give an expected mode for a
    router, the check expects Balanced. Resolve any `unknown` before you rely on the comparison.

## Optional reference documents {#2-kb}

The experiments here run without a search index. If your own prompts need documents, budget
separately for Azure AI Search, embeddings and the extra input tokens. `cost-router` doesn't retrieve
documents or add those service charges to the inference cost.

### Keep the same context for each model {#3-system-prompt}

1. Once you have approval, split the documents you're authorized to use into passages and embed
   them. The index has to match the embedding size, and `text-embedding-3-large` defaults to 3,072
   dimensions. Store `id`, `content` and `contentVector`. If Azure AI Search calls the embedding
   resource, give the search service's managed identity access to that resource only.
2. Embed the question, retrieve the permitted passages and keep their source references. Save that
   context and use the same copy for every arm and repeat.
3. Put the context and the output requirements in the task's `system_prompt`. In the
   [older adapter](foundry-live.md) they go in `ArenaTask.system`. Review what will leave your machine
   before you approve any paid call.

Once the setup is done, [preview your run plan](run-plan.md) and check the prompts, deployments and
budget before you authorize any inference.
