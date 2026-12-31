# Prepare Foundry access

You can [look through the experiments](../lab-notebook/index.md) or
[verify a saved record](ledger.md) without any Azure resources. To send your own requests to Model
Router, start with one router deployment and a Microsoft Entra ID identity. Add other deployments
only when a comparison needs them. If you already have a Foundry resource, the steps in
[Building it with the Foundry API](#foundry-api) take you from there to your first answer.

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
| Compare routing modes with a fixed model as in experiments 11–13 | Three router deployments, one for each mode, and one deployment to call directly. We used `gpt-5.6-sol` for the direct calls. You can also keep a single router deployment and [set the mode in each request](#mode-per-request) (preview). |
| Repeat the older four-way comparison from experiment 10 | A router deployment and the direct deployments for the [roles you assign](fleet.md). Reading the saved results of experiments 09–10 is free. |

### When a model needs its own deployment {#5-selection}

In [experiment 12](../lab-notebook/12-router-modes-measured.md) we sent requests to
`model-router-cost`, a router deployment in Cost mode, and all 68 graded replies came from
`grok-4-1-fast-reasoning`. The router can answer with a model you haven't deployed yourself, except for
Claude models, which need their own deployment. You need a Grok deployment only if you want to call Grok
directly for a comparison. If the resource also has a deployment of the model that the router picks, the
router can send the request there (preview). The request then counts toward that deployment's limit.

Our other two router deployments were `model-router` in Balanced mode and `model-router-quality` in
Quality mode. The name of a deployment doesn't set its mode, so check the mode and the available
models in Azure. Before you compare deployments, write down each one's model version, its mode and
any restriction on the models it can use.

### Calling several models directly {#4-fanout}

Sending a prompt directly to the nano, mini and full-size versions of `gpt-5.4` takes three
deployments, and you pay for three calls even if you keep only one answer. Budget for all three. With
a router, you send one request and it chooses the model.

## Prepare the resource and identity

`cost-router` doesn't create Azure resources for you. The sample scripts below create deployments and
assign a role, but the Foundry resource itself has to exist first. If you have one in an approved
subscription and region, use it. Otherwise, create one with the commands below.

??? example "Commands that create a Foundry resource"

    ```bash
    az login
    az group create --name '<resource-group>' --location '<region>'
    az cognitiveservices account create --yes --kind AIServices --sku S0 \
      --resource-group '<resource-group>' --location '<region>' \
      --name '<resource>' --custom-domain '<resource>'
    ```

    For `<region>`, use a region that offers Model Router, such as `koreacentral` or `eastus2`
    ([all regions](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router-models)).
    Skip the second command if you already have an approved resource group. The name after
    `--custom-domain` becomes the first part of the resource's address
    (`https://<resource>.openai.azure.com/`). You need it to authenticate with Microsoft Entra ID. If that
    name is taken, choose another one and use it in the address in step 3 as well.
    [Microsoft's guide](https://learn.microsoft.com/en-us/azure/ai-services/multi-service-resource) has
    the details.

1. [Clone the repository and create a virtual environment](install.md) with Python 3.11 or 3.12. In the
   repository root, install the optional packages that call Azure with
   `python -m pip install -e '.[foundry]'`. The offline `cost-router` examples work without them, but
   the Python samples below need them even offline.
2. Install the Azure CLI. On your own machine, you sign in to Microsoft Entra ID with `az login`. For
   code that runs in Azure, use a managed identity. Keep local key authentication
   [turned off](https://learn.microsoft.com/en-us/azure/ai-services/disable-local-auth), and don't put tokens
   or API keys in configuration files.
3. Check which roles you have. A Contributor can create deployments but can't assign roles or call the
   models. If your role doesn't allow something in this table, ask an administrator to do it.

    | To do this | You need |
    | --- | --- |
    | Create deployments | Contributor, or another role that can change the resource |
    | Give an account a role | Owner, or another role that can assign roles |
    | Call the models, read deployment settings | **Cognitive Services OpenAI User** |
    | Call the v1 address (in step 5 and in the v1 tab of step 4) | **Foundry User** |

Get explicit approval before you create a resource or deployments, change roles or incur costs.

## Building it with the Foundry API {#foundry-api}

Once the resource and packages are ready and you know which roles you have, work through the steps in
order. Run every command from the repository root. You get your first answer in step 4. Billing starts
there too, when you send a request with `--live`. Step 5 is optional.

The shell scripts in steps 1 and 2 change nothing in Azure until you add `--apply`. Without it, they look
up the IDs they need and print the commands they would send. The samples in the later steps contact Azure
only when you add `--live`. Without it, a small stand-in server on your own machine answers them.

### 1. Create the deployments {#create-deployments}

Sign in, and put the names of your resource group and your Foundry resource in `RG` and `ACCOUNT`. Keep
this terminal open, because the scripts in steps 1 and 2 read both variables too. The other commands show
which models and versions you can use on the resource, which deployments are already on it and how much
quota you have. Quota is counted in units of 1,000 tokens a minute. Each deployment takes 60 units (60,000
tokens a minute), and Azure refuses a deployment when there isn't enough left.

```bash
az login
export RG='<resource-group>' ACCOUNT='<resource>'

# Your subscription, the available models and versions, and the existing deployments
az account show --query name -o tsv
az cognitiveservices account list-models -g "$RG" -n "$ACCOUNT" -o table \
  --query "[].{name:name, version:version, skus:to_string(skus[].name)}"
az cognitiveservices account deployment list -g "$RG" -n "$ACCOUNT" -o table

# Your quota in this region (limit) and how much of it is in use (used)
az cognitiveservices usage list -o table \
  --location "$(az cognitiveservices account show -g "$RG" -n "$ACCOUNT" --query location -o tsv)" \
  --query "[].{name:name.value, used:currentValue, limit:limit}"
```

[`create_deployments.sh`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/create_deployments.sh)
creates three router deployments: `model-router-cost`, `model-router` (in Balanced mode) and
`model-router-quality`. It also deploys the four models that the samples call directly, which are
`gpt-5.6-sol`, `gpt-5.4`, `gpt-5.4-mini` and `gpt-5.4-nano`. Steps 3 to 5 use only `model-router`. To leave
a deployment out, delete the line that creates it.

If a deployment with one of these names already exists, the script **replaces its settings**, so compare
the names with the deployments you listed first. If a version or the SKU (`GlobalStandard`) isn't available
or approved for your region, change it in the file. Then create the deployments with one of the two tabs
below.

=== "Azure CLI"

    ```bash
    bash samples/foundry/create_deployments.sh           # print the commands
    bash samples/foundry/create_deployments.sh --apply   # create the deployments in Azure
    ```

    ```bash title="samples/foundry/create_deployments.sh"
    --8<-- "samples/foundry/create_deployments.sh:router"
    ```

    ??? example "The part that deploys the four models to call directly"

        ```bash title="samples/foundry/create_deployments.sh"
        --8<-- "samples/foundry/create_deployments.sh:direct"
        ```

=== "Bicep"

    [`model_router.bicep`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/model_router.bicep)
    creates the same deployments. It also gives the Cognitive Services OpenAI User role to the account that
    runs it, so you need permission to assign roles. You don't have to assign that role again in step 2. If
    you have already done that, the deployment fails with `RoleAssignmentExists`.

    ```bash
    # See what would change
    az deployment group what-if --resource-group "$RG" \
      --template-file samples/foundry/model_router.bicep --parameters account="$ACCOUNT"

    # Create the deployments and the role assignment in Azure
    az deployment group create --resource-group "$RG" \
      --template-file samples/foundry/model_router.bicep --parameters account="$ACCOUNT"
    ```

    ```typescript title="samples/foundry/model_router.bicep"
    --8<-- "samples/foundry/model_router.bicep:bicep"
    ```

The output contains your subscription ID. Keep it private, along with the values you filled in. Creating
the deployments is free, because Azure bills these models per token.

The environment variable `CAPACITY` (the parameter `capacity` in Bicep) sets how many tokens each
deployment can use per minute, in units of 1,000. The default of 60 allows 60,000 tokens a minute. Raise it
before you run a benchmark, or if you often get an HTTP 429. If the script stops partway because you ran
out of quota, run it again with a lower value. That also lowers the limit of the deployments it has already
created.

### 2. Give your account the role {#grant-access}

[`grant_access.sh`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grant_access.sh)
gives the signed-in account the Cognitive Services OpenAI User role on this resource. To give it to another
account, pass that account's object ID. For a managed identity, set `PRINCIPAL_TYPE=ServicePrincipal` too.

```bash
bash samples/foundry/grant_access.sh                         # print the command
bash samples/foundry/grant_access.sh --apply                 # give yourself the role
bash samples/foundry/grant_access.sh '<object-id>' --apply   # give it to another account
```

This role is enough for the Python, curl and Node.js tabs in step 4, which call the same address as our
experiments. Step 5 and the v1 tab in step 4 call the v1 address. For that address, Microsoft's Model
Router docs ask for the Foundry User role, so give the account that role too if you want to run them. The
role's name is changing, so the command uses its ID.

```bash
ROLE=53ca6127-db72-4b80-b1b0-d745d6d5456d bash samples/foundry/grant_access.sh --apply   # Foundry User
```

```bash title="samples/foundry/grant_access.sh"
--8<-- "samples/foundry/grant_access.sh:grant"
```

If you can't assign roles, run the script without `--apply`, send the command it prints to an administrator
and ask them to run it. Changes to roles and deployments can take a few minutes to take effect.

### 3. Fill in `.env` and check your access {#check-access}

Create `.env` in the repository root with the two lines below. The first is the **HTTPS address of the
resource**, not a project URL or the path to an individual deployment. The second is the name of your router
deployment.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
```

[`check_access.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/check_access.py)
checks that you can sign in and that your account has access to the resource. It only reads settings and
never sends a prompt, so it's free. The second command below also lists the routing mode of each deployment.
It needs the resource ID, which you'll find after `--scope` in the command that `grant_access.sh` prints,
even without `--apply`.

```bash
python samples/foundry/check_access.py --live
python samples/foundry/check_access.py --live --resource-id '<resource-id>'
```

When the output says `access: ok`, go on to step 4. `access: no` usually means that the role is missing or
hasn't taken effect yet. If you do have the role, check whether the resource's network rules are blocking
you. In the list of modes, a router without a `routing` setting appears as Balanced, the default mode.

??? example "How the access check works"

    ```python title="samples/foundry/check_access.py"
    --8<-- "samples/foundry/check_access.py:check"
    ```

### 4. Send the first request {#first-request}

All four tabs send the same coding task to the same router deployment. Choose one and run it on the
stand-in server first. Then add `--live` to send the request to your own deployment. That request is billed.

=== "Python"

    [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)
    sends the request the way we did in the experiments, to an address with `api-version=2024-10-21`. Use it
    if you want your requests to match ours. The `ask` function and the code that creates the client are on
    the [sample code page](foundry-samples.md#first-call).

    ```python title="samples/foundry/first_call.py"
    --8<-- "samples/foundry/first_call.py:call"
    ```

    ```bash
    python samples/foundry/first_call.py          # free, on the stand-in server
    python samples/foundry/first_call.py --live   # calls your Azure deployment (billed)
    ```

=== "v1 address"

    For new code, use the v1 address, which [Microsoft's docs](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-apis)
    show first. [`first_call_v1.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call_v1.py)
    leaves out the `api-version` and gets its token for `https://ai.azure.com/.default`.

    ```python title="samples/foundry/first_call_v1.py"
    --8<-- "samples/foundry/first_call_v1.py:v1"
    ```

    ```bash
    python samples/foundry/first_call_v1.py          # free, on the stand-in server
    python samples/foundry/first_call_v1.py --live   # calls your Azure deployment (billed)
    ```

    If you get an HTTP 401 or 403, check that you gave the account the Foundry User role in step 2. To call
    Model Router without deploying it, add `--deployment auto` (preview).

=== "curl"

    Use [`first_call.sh`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.sh)
    to see the raw request or to test from a shell without an SDK. The script doesn't read `.env`, so load
    the file into your shell before you add `--live`.

    ```bash title="samples/foundry/first_call.sh"
    --8<-- "samples/foundry/first_call.sh:curl"
    ```

    ```bash
    bash samples/foundry/first_call.sh          # free, on the stand-in server
    set -a; . ./.env; set +a                    # load .env into your shell
    bash samples/foundry/first_call.sh --live   # calls your Azure deployment (billed)
    ```

=== "Node.js"

    Start from [`first_call.mjs`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.mjs)
    if your app runs on Node.js. It calls the same address as the Python tab and needs Node.js 22 or newer.

    ```javascript title="samples/foundry/first_call.mjs"
    --8<-- "samples/foundry/first_call.mjs:js"
    ```

    ```bash
    npm install --no-save openai @azure/identity

    # free, on the stand-in server
    node samples/foundry/first_call.mjs
    # calls your Azure deployment (billed)
    node --env-file=.env samples/foundry/first_call.mjs --live
    ```

```text title="Output of first_call.py on the stand-in server"
requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
```

`answered` is the `model` field of the reply, which names the model that the router picked. The stand-in
server made up the model and token counts above. With `--live` you see what your own deployment returned.
The [sample code page](foundry-samples.md#own-project) has a complete program to copy into your own project.

### 5. Set the routing mode per request (preview) {#mode-per-request}

We used one router deployment per mode in experiments 11–13, but one deployment can cover all three. To set
the mode in a request, send it to the v1 address with the header
`Foundry-Features: ModelRouterControls=V1Preview` and a `routing_config`. That mode then replaces the one
set on the deployment. This is a preview feature [described by Microsoft](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-routing-controls),
and we didn't use it in the experiments.

```python title="samples/foundry/mode_per_request.py"
--8<-- "samples/foundry/mode_per_request.py:mode"
```

```bash
python samples/foundry/mode_per_request.py          # free, on the stand-in server
python samples/foundry/mode_per_request.py --live   # 3 calls to your Azure deployment (billed)
```

```text title="Output from the stand-in server"
cost      answered by grok-4-1-fast-reasoning
balanced  answered by gpt-5.4-2026-03-05
quality   answered by gpt-5.5-2026-04-24
```

The stand-in server takes these names from a fixed list, so they say nothing about your deployment. The
full file is
[`mode_per_request.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/mode_per_request.py),
and [Foundry API sample code](foundry-samples.md) has all the other samples.

## Give the plan and the client the same settings {#7-code}

`cost-router config init` creates `.foundry.local.yaml`, the file that holds your run plan. Run it
once, then edit the settings below and keep the template's other fields. The endpoint is the resource
address you put in `.env` in [step 3](#check-access). If you want to compare the three routers from
step 1 with `gpt-5.6-sol`, [copy `four_routes.example.yaml`](run-plan.md#foundry-api) instead. It
already lists all four deployments.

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
`.env`. The address is already there from step 3, so add the two lines below. Check your exported
variables too, because they override `.env`.

```dotenv
AZURE_AI_FOUNDRY_AUTH=entra
AZURE_AI_FOUNDRY_API_VERSION=2024-10-21
```

`cost-router foundry status` shows local configuration only. Even `credentialed: yes` doesn't prove
that you have a valid token. Keep `.foundry.local.yaml` and `.env` out of Git. Before you share
diagnostics, remove hosts, IDs, deployment names, query strings, key fragments and private rates.

??? note "Optional check of the plan against Azure, without sending prompts"
    If you have permission to contact Azure, run
    `cost-router doctor --config .foundry.local.yaml --check-identity`. It repeats the access check from
    step 3 and also compares your deployments with the plan. The checks are read-only and report three
    separate results:

    | Check | What it tests |
    | --- | --- |
    | `token_acquired` | Whether the identity can get a Microsoft Entra token. |
    | `data_plane_rbac_verified` | Whether the identity can read the models endpoint. This doesn't test inference. |
    | `deployment_config_verified` | Whether the router mode, or the direct model's name and version, matches the plan. |

    The deployment check uses version `2026-07-15-preview` of the management API, which is separate
    from the inference API version in the YAML. If the plan doesn't give an expected mode for a
    router, the check expects Balanced. Upper and lower case don't matter, so `Cost` in the plan matches
    the `cost` that the script in step 1 sets. Resolve any `unknown` before you rely on the comparison.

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
