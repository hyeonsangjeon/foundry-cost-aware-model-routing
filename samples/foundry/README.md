# Foundry API samples

These files show how to set up Model Router in Azure AI Foundry, call it and do what we did in
the experiments, such as comparing routing modes or trying models in order. Most of them send
the same requests as the client we used for the experiments on Azure
([`src/router/foundry_live.py`](../../src/router/foundry_live.py)).

The website shows them next to the experiments they come from:
[English](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/foundry-samples/) /
[한국어](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/manual/foundry-samples/)

## Run them for free

From the repository root, with Python 3.11 or 3.12:

```bash
python3.12 -m venv .venv  # or python3.11
source .venv/bin/activate
python -m pip install -e '.[foundry]'
python samples/foundry/first_call.py
```

By default the samples talk to [`offline_server.py`](offline_server.py), a small stand-in server
on your own machine. Nothing goes to Azure and nothing is billed. The server takes the code in
its answers from our benchmark files and makes up the token counts, so the output shows how a
sample works and says nothing about a model.

## Run them on your deployments

Create the deployments and grant access with the files under "Set up Azure" below. Then put the
address of your resource and the name of your router deployment in a `.env` file in the
repository root (Git ignores it), sign in and add `--live`. Every prompt sent with `--live` is
billed.

```dotenv
AZURE_AI_FOUNDRY_ENDPOINT=https://<resource>.openai.azure.com/
AZURE_AI_FOUNDRY_MODEL_ROUTER=model-router
```

```bash
az login
python samples/foundry/check_access.py --live   # sends no prompt
python samples/foundry/first_call.py --live
```

A sample that makes several calls prints how many before it starts. `record_calls.py` also needs
`--out` and the name of a file to save the calls to. For a measurement with a budget and an
approval step, use `cost-router benchmark run` with a run plan such as
[`four_routes.example.yaml`](four_routes.example.yaml).

## Use Model Router in your own project

The website has [a complete program](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/foundry-samples/#own-project)
that needs only `openai` and `azure-identity`, and nothing from this repository. To try it for
free, run it against the stand-in server:

```bash
# from the folder with ask_router.py, if you cloned the repository into your home folder
python ~/foundry-cost-aware-model-routing/samples/foundry/offline_server.py --run ask_router.py
```

This also works for your own Python files, as long as they read the address from
`AZURE_AI_FOUNDRY_ENDPOINT`. A program that tries to connect anywhere else stops before it does,
but this doesn't cover other processes that the program starts. The stand-in only answers chat
completions.

The samples that choose between models, grade answers or work out costs use this repository's
coding tasks and its `router` package. In your own code, replace `load_task` with your prompt
and `grade` with your own check. To use our cost calculation, install this repository too.

## Files

| Set up Azure | |
| --- | --- |
| [`create_deployments.sh`](create_deployments.sh) | Create three router deployments (Cost, Balanced, Quality) and one deployment for each model the samples call directly |
| [`model_router.bicep`](model_router.bicep) | The same deployments and the role assignment in Bicep |
| [`grant_access.sh`](grant_access.sh) | Give a user or a managed identity the role needed to call the models |
| [`check_access.py`](check_access.py) | Check sign-in, access and routing modes without sending a prompt |
| [`four_routes.example.yaml`](four_routes.example.yaml) | A run plan like the one behind experiments 12 and 13 |

| Call a deployment | |
| --- | --- |
| [`foundry_client.py`](foundry_client.py) | Sign in, send one request and read the reply; most of the other Python samples import it |
| [`first_call.py`](first_call.py) | Send a request to Model Router and see which model answered |
| [`first_call_v1.py`](first_call_v1.py) | The same request on the v1 address, without an `api-version` |
| [`first_call.sh`](first_call.sh), [`first_call.mjs`](first_call.mjs) | The same request with curl and from Node.js |
| [`mode_per_request.py`](mode_per_request.py) | Send one prompt to the same router deployment in Cost, Balanced and Quality mode (preview) |
| [`output_limit.py`](output_limit.py) | Send one task with two output limits and check whether any code comes back |
| [`timeout_and_retry.py`](timeout_and_retry.py) | Set the read timeout and choose which errors to retry |
| [`cache_tokens.py`](cache_tokens.py) | Send the same prompt three times and see how much of it was cached |

| Choose between models | |
| --- | --- |
| [`try_in_order.py`](try_in_order.py) | Try the cheapest model first and stop at the first pass |
| [`call_in_parallel.py`](call_in_parallel.py) | Send one prompt to three models at once and keep the cheapest answer that passes |
| [`choose_approach.py`](choose_approach.py) | Call the models in order or all at once, depending on the task value |
| [`pick_once.py`](pick_once.py) | Pick one model based on the task's difficulty and call only that one |
| [`compare_approaches.py`](compare_approaches.py) | Run one task through five approaches and compare the cost and the wait |
| [`compare_routes.py`](compare_routes.py) | Compare the Cost, Balanced and Quality routes with direct calls |
| [`local_then_foundry.yaml`](local_then_foundry.yaml) | A preset for the local proxy that tries a local model first, then a Foundry deployment |

| Cost and records | |
| --- | --- |
| [`calculate_cost.py`](calculate_cost.py) | Work out what a reply cost from its tokens and a rate card |
| [`grade_code.py`](grade_code.py) | Run the returned code against the task's tests |
| [`budget_limit.py`](budget_limit.py) | Stop when the next call could go over the budget |
| [`record_calls.py`](record_calls.py) | Save calls and verify them later without calling Azure |
