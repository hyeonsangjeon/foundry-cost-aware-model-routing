# 09 Sending five requests to Model Router {#09-our-first-five-model-router-requests}

[Experiment 08](08-arena.md) was the last of the simulations. For experiment 09, on July 20, 2026, we sent
five coding prompts to a real Model Router deployment in Azure AI Foundry. GPT-5.4 answered three of them
and Grok answered two, although we hadn't deployed Grok on this account.

We recorded which model answered, how many tokens it used and how long it took. We didn't grade the
answers, so we can't say which model was more accurate.

## Model named in each reply {#which-model-answered-each-request}

In the request, `model` is the name of the deployment we call. In the reply, `response.model` is the
name of the model that answered. The table is from one timed run of the
[five prompts](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/telemetry/curated-arena-live.sample.jsonl).

| Task | Requested deployment | Model in the reply | Elapsed |
| --- | --- | --- | ---: |
| `t-0001` Turn "Hello, World!" into `hello-world` | `model-router` | `grok-4-1-fast-reasoning` | 11.11 s |
| `t-0003` Make `parse_duration` accept `1h30m` | `model-router` | `gpt-5.4-2026-03-05` | 6.72 s |
| `t-0004` Plan cursor pagination for `GET /orders` | `model-router` | `gpt-5.4-2026-03-05` | 12.19 s |
| `t-0005` Review an HTTP retry change | `model-router` | `gpt-5.4-2026-03-05` | 7.10 s |
| `t-0006` Write tests for `merge_intervals` | `model-router` | `grok-4-1-fast-reasoning` | 10.84 s |

Grok wrote a `slugify` function using `re` and a set of `unittest` cases. GPT-5.4 handled the patch, the
plan and the review. In another run of the same prompts, each task went to the same model as in the
table, but the token counts and times were different.

We sent one request per task to a single deployment, and the answer could come from a model we hadn't
deployed ourselves. The [offline experiments](index.md#method) use placeholder models, so they couldn't
show that. The replies don't say why Foundry chose one model over the other.

<figure markdown="span">
  ![A keyless call to model-router returns either GPT-5.4 or Grok in response.model.](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)
  <figcaption>We had deployed GPT-5.4, mini and nano for direct calls. These five requests all went to the router instead.</figcaption>
</figure>

## Zero output tokens and a missing router charge

Both Grok replies finished with `finish_reason=stop` and contained code, but our records show 0 output
tokens for them. GPT models include reasoning tokens in `completion_tokens`, while
[Grok reports them separately](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/partner-models/grok/capabilities/reasoning).
The [adapter](../manual/foundry-live.md) we used for experiments 09 to 13 subtracted the reasoning tokens
from `completion_tokens` for every model, so the tokens in Grok's answers never made it into our records.
We have since fixed the adapter and left the saved records as they were. To find out whether one of these
replies contains an answer, you have to look at its text.

The token counts are based on the usage reported in each reply. The costs we calculated from them are
incomplete, because our rates didn't include the markup that Model Router charges on input tokens. We
keep those amounts as a record and don't use them to compare cost or savings.

??? note "Token counts and the costs we calculated"

    These figures are from the timed run above. We used the [example v1 rates](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/illustrative.yaml),
    which cover only the tokens of the model that answered. The amounts aren't an Azure invoice, and we
    don't add them up.

    | Task | Class | Input | Output | Reasoning | Cost without the markup |
    | --- | --- | ---: | ---: | ---: | ---: |
    | `t-0001` | `generate` | 54 | 0 | 1,078 | $0.004326 |
    | `t-0003` | `repo_patch` | 72 | 541 | 10 | $0.002276 |
    | `t-0004` | `plan` | 50 | 1,032 | 158 | $0.004810 |
    | `t-0005` | `validate` | 53 | 543 | 76 | $0.002529 |
    | `t-0006` | `test` | 59 | 0 | 1,293 | $0.005187 |

    We didn't save a markup rate for the day of the run, and we didn't estimate one afterwards. A
    [pricing annotation](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)
    keeps the original amounts as they were and rules out using them in cost comparisons. It also says not
    to quote the cost comparison in the `_note` of the four-way run linked at the end of this page.
    `composite-rate-card-v2`, the pricing method we adopted after this run, includes both the markup and
    the charge for the model that answered. Calling a model directly has no router markup.

??? note "How we connected and how the run is labeled"

    This was the first live run in this repository. It is labeled `measured=true`, `provenance=live`,
    `selection=azure-model-router` and `spend_source=provider-usage`, because the model names, token
    usage and elapsed times came from real calls. `coverage_measured=false` marks the answers as
    ungraded. The run covers only five tasks on one tenant, so treat the result as directional
    (`evidence_tier=directional`).

    We called `model-router` version `2025-11-18`. The account had API keys turned off
    (`disableLocalAuth=true`), so we signed in through Microsoft Entra ID. The identity we used with
    `az login` had the Cognitive Services OpenAI User role, and the token scope was
    `https://cognitiveservices.azure.com/.default`.

    The response IDs came in different formats. GPT-5.4 IDs began with `chatcmpl-` and Grok IDs were
    UUIDs, but we went by `response.model` to tell which model had answered. The
    [Foundry setup guide](../manual/foundry-setup.md) explains the configuration, and our
    [development log](/foundry-cost-aware-model-routing/ko/lab-notebook/devlog/), which is in Korean, has
    notes on this run.

## Check the model counts offline { #how-to-reproduce }

With the CLI installed in a checkout of the repository, you can replay a
[saved usage sample](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-usage.sample.json).
The command is called `foundry live`, but it doesn't call Azure unless you add `--live`.

```bash
cost-router foundry live --recorded samples/responses/model-router-usage.sample.json \
  --workload samples/telemetry/curated-arena-live.sample.jsonl --json
```

In the output, `model_counts` shows 3 replies from `gpt-5.4` and 2 from `grok-4-1-fast-reasoning`, the
same split as in the table above. The sample comes from a separate run, so its token counts are
different, and its model names leave out the date suffix. Because the command reads a saved file, the
output is labeled `provenance=recorded` and `measured=false`. The `router_cost_disclosure` field explains
why the dollar amount is incomplete.

## Building it with the Foundry API {#foundry-api}

This code signs in with Microsoft Entra ID, as we did for experiment 09, and sends one request to Model
Router. The timeouts, the output limit and `max_retries=0`, which turns off the SDK's automatic retries,
come from later experiments.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:connect"


--8<-- "samples/foundry/foundry_client.py:ask"
```

```bash
python samples/foundry/first_call.py          # free, on the stand-in server
python samples/foundry/first_call.py --live   # calls your Azure deployment (billed)
```

```text title="Output from the stand-in server"
Offline replies. Nothing is sent to Azure (measured=false).

requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
```

The output names Grok, but the reply comes from a stand-in server on your own machine and isn't a result
from experiment 09. To see which model answers a prompt of your own, add `--prompt "..."` to the `--live`
command. The functions above are in
[`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py),
and [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)
calls them. [Foundry API sample code](../manual/foundry-samples.md#live) explains what to
set up before you use `--live`.

On July 20 we also ran the same five prompts [four different ways](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)
and saved every call. In [experiment 10](10-measured-ledger.md) we checked that saved run offline, one
call at a time.
