---
hide: [navigation]
description: Sample code for deploying and calling Model Router on Azure AI Foundry, with runnable files for choosing models, working out cost, grading answers and keeping records.
---

# Foundry API sample code

These samples use the Foundry API to do what the experiments and guides on this site describe. They're in the repository's
[`samples/foundry`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/samples/foundry)
folder, and most of them send the same requests as the client we used for the experiments. By default a small stand-in
server on your own machine answers, so the samples are free and need no Azure account. With `--live` they call your Azure
deployments, and you pay for the prompts they send.

## Installing the samples and sending a first request {#first-call}

You need Python 3.11 or 3.12. Clone the repository, install it with the Foundry packages in a virtual environment and run
the first sample. On Windows, use a WSL terminal. If you use uv or have already installed the repository, see
[Run your first offline experiment](install.md#foundry-api).

```bash
git clone https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing
cd foundry-cost-aware-model-routing
python3.12 -m venv .venv  # or python3.11
source .venv/bin/activate
python -m pip install -e '.[foundry]'
python samples/foundry/first_call.py
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
time:      0.2 s
```

The sample called the `model-router` deployment, and a model with a different name answered. The code it returned follows
below these lines. The answers and token counts from the stand-in are examples, so don't use them to judge a model. The first function below signs in and the second sends
the request. Most of the other Python samples import them. The deployment name goes into `model` in the request, and
`model` in the reply names the model that answered.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:connect"


--8<-- "samples/foundry/foundry_client.py:ask"
```

The full code, including the `Reply` class that both functions use, is in [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py).

## Running the samples on your own deployments {#live}

[Set up the deployments and access](foundry-setup.md), then put the resource address and the name of your router
deployment in a `.env` file in the repository root.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
```

Sign in with `az login` and check your access first. Neither step sends a prompt. The last command sends the first billed
request.

```bash
az login
python samples/foundry/check_access.py --live
python samples/foundry/first_call.py --live
```

The other Python samples accept `--live` too. Some of them call models directly, so those models need deployments as
well. If one is missing, the last line of the error names it. `record_calls.py` also needs `--out` and the name of a file
to save the calls to.

By default the samples send coding tasks from experiment 12. There, a request cost $0.001 on average on the Cost route
and $0.023 on the Quality route. For a measurement that needs a budget and an approval step, use a [run plan](run-plan.md) and
`cost-router benchmark run` instead.

## Calling it from your own project {#own-project}

The samples above import code from this repository. For your own project, start with the file below, which needs only
these two packages.

```bash
python -m pip install openai azure-identity
```

```python title="ask_router.py"
import os

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI

client = AzureOpenAI(
    azure_endpoint=os.environ["AZURE_AI_FOUNDRY_ENDPOINT"],
    api_version="2024-10-21",
    azure_ad_token_provider=get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    ),
    max_retries=0,  # a request that is sent again can be billed again
)

response = client.chat.completions.create(
    model="model-router",  # the name of your router deployment
    messages=[{"role": "user", "content": "Write slugify(title) in Python."}],
    max_completion_tokens=8192,
)
print("answered by", response.model)
print(response.choices[0].message.content)
```

Try it for free first with the command below. The stand-in server answers instead of Azure. This also works for your own
Python files, as long as they read the address from `AZURE_AI_FOUNDRY_ENDPOINT`. A program that tries to connect
anywhere else stops before it does, but this doesn't cover other processes that the program starts. The stand-in only
answers chat completions.

```bash
# from the folder with ask_router.py, if you cloned the repository into your home folder
python ~/foundry-cost-aware-model-routing/samples/foundry/offline_server.py --run ask_router.py
```

To call Azure, sign in with `az login`, put the address of your resource in the environment variable
`AZURE_AI_FOUNDRY_ENDPOINT` and run `python ask_router.py`. The file has no `--live` option, so this request is billed.

This code calls the address with an `api-version` that we used in the experiments. For the v1 address and the role it
needs, see [step 4 of Prepare Foundry access](foundry-setup.md#first-request).

## Deploying on Azure and granting access {#setup}

The scripts change Azure only when you add `--apply`. Without it, they print the commands they would send.

<div class="lab-files" markdown>

??? example "Create three router deployments and one for each model to call directly `create_deployments.sh`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/create_deployments.sh) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```bash
    --8<-- "samples/foundry/create_deployments.sh"
    ```

??? example "Create the same deployments with Bicep `model_router.bicep`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/model_router.bicep) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```typescript
    --8<-- "samples/foundry/model_router.bicep"
    ```

??? example "Give a user or a managed identity the role to call the models `grant_access.sh`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grant_access.sh) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```bash
    --8<-- "samples/foundry/grant_access.sh"
    ```

??? example "Check access without sending a prompt `check_access.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/check_access.py) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```python
    --8<-- "samples/foundry/check_access.py"
    ```

??? example "Write a run plan that compares four routes `four_routes.example.yaml`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml) / [Read the explanation in Review a run before spending](run-plan.md#foundry-api)

    ```yaml
    --8<-- "samples/foundry/four_routes.example.yaml"
    ```

</div>

## Calling Model Router {#calls}

<div class="lab-files" markdown>

??? example "Send a request from Python and see which model answered `first_call.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py) / [Read the explanation in Experiment 09](../lab-notebook/09-live-routing-proof.md#foundry-api)

    ```python
    --8<-- "samples/foundry/first_call.py"
    ```

??? example "Call the v1 address, which has no api-version `first_call_v1.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call_v1.py) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```python
    --8<-- "samples/foundry/first_call_v1.py"
    ```

??? example "Set the routing mode for each request (preview) `mode_per_request.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/mode_per_request.py) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```python
    --8<-- "samples/foundry/mode_per_request.py"
    ```

??? example "Call it with curl `first_call.sh`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.sh) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```bash
    --8<-- "samples/foundry/first_call.sh"
    ```

??? example "Call it from Node.js `first_call.mjs`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.mjs) / [Read the explanation in Prepare Foundry access](foundry-setup.md#foundry-api)

    ```javascript
    --8<-- "samples/foundry/first_call.mjs"
    ```

??? example "Send one task with two output limits and check whether any code comes back `output_limit.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/output_limit.py) / [Read the explanation in Experiment 11](../lab-notebook/11-router-modes-void.md#foundry-api)

    ```python
    --8<-- "samples/foundry/output_limit.py"
    ```

??? example "Set the timeout and choose which errors to retry `timeout_and_retry.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/timeout_and_retry.py) / [Read the explanation in Experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md#foundry-api)

    ```python
    --8<-- "samples/foundry/timeout_and_retry.py"
    ```

??? example "Send the same prompt three times and see how much of it was cached `cache_tokens.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/cache_tokens.py) / [Read the explanation in Prompt caching](prompt-cache-observed.md#foundry-api)

    ```python
    --8<-- "samples/foundry/cache_tokens.py"
    ```

</div>

## Choosing between models {#approaches}

These samples run on the coding tasks in this repository. In your own code, replace `load_task` with your prompt and
`grade` with your own check. The cost calculation uses this repository's `router` package, so install the repository
in your environment too.

<div class="lab-files" markdown>

??? example "Try the cheapest model first and stop at the first pass `try_in_order.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py) / [Read the explanation in Experiment 01](../lab-notebook/01-hero.md#foundry-api)

    ```python
    --8<-- "samples/foundry/try_in_order.py"
    ```

??? example "Send one prompt to three models at once `call_in_parallel.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py) / [Read the explanation in Experiment 05](../lab-notebook/05-ensemble-fanout.md#foundry-api)

    ```python
    --8<-- "samples/foundry/call_in_parallel.py"
    ```

??? example "Call the models in order or all at once, depending on the task value `choose_approach.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py) / [Read the explanation in Experiment 06](../lab-notebook/06-fanout-dial.md#foundry-api)

    ```python
    --8<-- "samples/foundry/choose_approach.py"
    ```

??? example "Pick one model based on the task's difficulty `pick_once.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/pick_once.py) / [Read the explanation in Experiment 07](../lab-notebook/07-model-router.md#foundry-api)

    ```python
    --8<-- "samples/foundry/pick_once.py"
    ```

??? example "Compare five approaches on one task `compare_approaches.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py) / [Read the explanation in Experiment 08](../lab-notebook/08-arena.md#foundry-api)

    ```python
    --8<-- "samples/foundry/compare_approaches.py"
    ```

??? example "Compare Cost, Balanced, Quality and direct calls `compare_routes.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) / [Read the explanation in Experiment 12](../lab-notebook/12-router-modes-measured.md#foundry-api)

    ```python
    --8<-- "samples/foundry/compare_routes.py"
    ```

??? example "Use a local model first and fall back to Foundry `local_then_foundry.yaml`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/local_then_foundry.yaml) / [Read the explanation in Route a chat request to a local model](openai-proxy.md#foundry-api)

    ```yaml
    --8<-- "samples/foundry/local_then_foundry.yaml"
    ```

</div>

## Working out cost and keeping records {#results}

<div class="lab-files" markdown>

??? example "Work out the cost from token counts and a rate card `calculate_cost.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py) / [Read the explanation in Measurement protocol](measurement-protocol.md#foundry-api)

    ```python
    --8<-- "samples/foundry/calculate_cost.py"
    ```

??? example "Grade the returned code with tests `grade_code.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py) / [Read the explanation in Measurement protocol](measurement-protocol.md#foundry-api)

    ```python
    --8<-- "samples/foundry/grade_code.py"
    ```

??? example "Stop when the next call could go over the budget `budget_limit.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/budget_limit.py) / [Read the explanation in Review a run before spending](run-plan.md#foundry-api)

    ```python
    --8<-- "samples/foundry/budget_limit.py"
    ```

??? example "Save calls and verify them later `record_calls.py`"
    [View on GitHub](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py) / [Read the explanation in Experiment 10](../lab-notebook/10-measured-ledger.md#foundry-api)

    ```python
    --8<-- "samples/foundry/record_calls.py"
    ```

</div>
