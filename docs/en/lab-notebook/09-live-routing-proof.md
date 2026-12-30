# 09 One deployment, two models

We replaced [experiment 08’s simulated router](08-arena.md) with one Azure AI Foundry
Model Router deployment. Five coding prompts came back with **three GPT-5.4 replies
and two from Grok**. We hadn’t deployed Grok on this account.

## Who wrote the code?

The request’s `model` field names the deployment **we called**. The reply’s
`response.model` names the backend **that answered**. Here’s one timed run of the
[five prompts](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/telemetry/curated-arena-live.sample.jsonl).

| Task | Requested deployment | Model in the reply | Elapsed |
| --- | --- | --- | ---: |
| `t-0001` Turn “Hello, World!” into `hello-world` | `model-router` | `grok-4-1-fast-reasoning` | 11.11 s |
| `t-0003` Teach `parse_duration` to read `1h30m` | `model-router` | `gpt-5.4-2026-03-05` | 6.72 s |
| `t-0004` Plan cursor pagination for `GET /orders` | `model-router` | `gpt-5.4-2026-03-05` | 12.19 s |
| `t-0005` Review an HTTP retry change | `model-router` | `gpt-5.4-2026-03-05` | 7.10 s |
| `t-0006` Write tests for `merge_intervals` | `model-router` | `grok-4-1-fast-reasoning` | 10.84 s |

Grok returned a `slugify` function using `re` and a set of `unittest` cases. GPT-5.4
handled the patch, design and review. The same tasks went to the same models in two
independent runs, but the token counts and times varied.

That’s more than [the offline experiments](index.md#method) could tell us: the app
sent **one request per task**, and the possible replies weren’t limited to our direct
deployments. It doesn’t tell us why Foundry chose either model. We didn’t run the
answers through a grader, so we can’t say which one was more accurate.

<figure markdown="span">
  ![One keyless call to model-router returns either GPT-5.4 or Grok in response.model.](/foundry-cost-aware-model-routing/assets/azure-architecture.svg)
  <figcaption>We had deployed GPT-5.4, mini and nano for direct calls. We didn’t ask those three to compete on these five requests.</figcaption>
</figure>

## Zero output tokens, but a Python function

Both Grok replies finished with `finish_reason=stop` and contained text. Our
[adapter](../manual/foundry-live.md) reports reasoning separately and sets `output`
to `max(completion_tokens - reasoning_tokens, 0)`. A zero in **that counter** isn’t
proof of an empty answer. We’d need the answer itself to grade it.

The old pricing calculation also left out the **router input markup**. The token
counts are useful; the amounts aren’t usable for a cost or savings comparison.

??? note "Token counts and the incomplete historical prices"

    These are the timed run’s original figures. The [illustrative v1 rates](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/illustrative.yaml)
    cover only the backend tokens. We keep the amounts as historical values
    without adding them up. They’re not an Azure invoice.

    | Task | Class | Input | Output | Reasoning | Incomplete amount |
    | --- | --- | ---: | ---: | ---: | ---: |
    | `t-0001` | `generate` | 54 | 0 | 1,078 | $0.004326 |
    | `t-0003` | `repo_patch` | 72 | 541 | 10 | $0.002276 |
    | `t-0004` | `plan` | 50 | 1,032 | 158 | $0.004810 |
    | `t-0005` | `validate` | 53 | 543 | 76 | $0.002529 |
    | `t-0006` | `test` | 59 | 0 | 1,293 | $0.005187 |

    There’s no markup rate pinned for this capture window. The
    [pricing annotation](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)
    preserves the originals and rules out cost comparisons, including the one in
    the old sample’s `_note`. The later `composite-rate-card-v2` accounts for both
    charges. Direct calls don’t incur the router markup.

??? note "Connection and evidence"

    This was our first live measurement: `measured=true`, `provenance=live`,
    `selection=azure-model-router`, `spend_source=provider-usage`. Model, usage and
    wall-clock latency were observed; `coverage_measured=false` means **ungraded**.
    Five tasks on one tenant give only directional evidence (`evidence_tier=directional`).

    We called `model-router` version `2025-11-18` with Microsoft Entra ID, not an API
    key. Local authentication was disabled (`disableLocalAuth=true`). The identity
    signed in with `az login` had the Cognitive Services OpenAI User role and used
    the `https://cognitiveservices.azure.com/.default` scope.

    The GPT-5.4 response IDs began with `chatcmpl-` and the Grok IDs were UUIDs.
    We used `response.model`, not the ID format, to identify the backend.
    See the [Foundry setup](../manual/foundry-setup.md) and
    [development log in Korean](/foundry-cost-aware-model-routing/ko/lab-notebook/devlog/).

## Check the model split offline { #how-to-reproduce }

From a checkout with the CLI installed, replay the
[saved usage sample](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-usage.sample.json).
Despite its name, `foundry live` makes no Azure calls without `--live`.

```bash
cost-router foundry live --recorded samples/responses/model-router-usage.sample.json \
  --workload samples/telemetry/curated-arena-live.sample.jsonl --json
```

Look for `model_counts`: `gpt-5.4` 3, `grok-4-1-fast-reasoning` 2. The saved sample
drops the date suffix and comes from a **separate capture**, so don’t expect the
token counts above. Its replay says `provenance=recorded`, `measured=false`;
`router_cost_disclosure` explains why the dollar figure can’t be used.

We also ran [all four strategies on these prompts](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json).
[Experiment 10](10-measured-ledger.md) checks that capture offline, one call at a time.
