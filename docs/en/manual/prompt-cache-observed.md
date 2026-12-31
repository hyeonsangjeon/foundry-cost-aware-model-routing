# Checking prompt caching in the saved logs { #prompt-cache-observed-in-the-sealed-runs }

In each of experiments 11, 12 and 13 we sent 24 coding tasks through four routes, three times each.
We went back to the saved logs to see whether the same model answered each repeat and how much of
the input was recorded as cached.

Within a run, the router never switched models between repeats of a task. The model name doesn't
show whether any of the prompt was reused, so we looked at the cached-token counts as well. Those
are harder to interpret, because a zero in our logs can mean that nothing was reused or that the
API didn't report a count (section 2).

Cached tokens showed up as early as the first request of each run. That request asked
`model-router-cost` to write `span_gaps`, a Python function that turns `[2, 5, 9]` into `[3, 4]`.
`grok-4-1-fast-reasoning` answered, and 149 of the 155 input tokens were recorded as cached before
we had repeated anything in that run.

## 1. The logs we read { #1-what-this-is }

On August 19, 2026 we reread the `traces.jsonl` files saved from those three paid Foundry runs. We
sent no new requests. We hadn't predicted anything about caching in the preregistrations or planned
a test for it, so everything on this page is an observation made after the fact. The
[published routing results](routing-measured-results.md) haven't changed.

| Route | Requested deployment | Models that answered across the three runs | HTTP 200 replies |
| --- | --- | --- | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` only | 208 |
| `router-balanced` | `model-router` | Grok, `gpt-5.4`, `gpt-5.5`, `gpt-5.6-sol`, `gpt-5.6-terra` | 209 |
| `router-quality` | `model-router-quality` | `gpt-5`, `gpt-5.5`, `gpt-5.6-sol` | 212 |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` without a router | 216 |

Each run had 24 tasks × 4 routes × 3 repeats = 288 attempts, and each attempt has one row in the
log. Of the 864 rows across the three runs, we used the 845 with an HTTP 200 reply. The other 19
timed out (HTTP 408) and have zero input tokens recorded, so there was nothing in them to count.
Some of the 845 replies had no code to grade. We included them anyway, because this page only looks
at token counts.

We voided the comparison in [experiment 11](../lab-notebook/11-router-modes-void.md) for two
separate reasons. Only 79.2% of the Quality attempts could be graded, short of the 90% we
required, and 43.4% of all attempts couldn't be priced. We use its token counts here, but the
comparison stays void. [Experiment 12](../lab-notebook/12-router-modes-measured.md) fixed both
problems. [Experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md) raised the read
timeout, and 12 of its Balanced replies couldn't be priced.

## 2. What a zero in the logs means { #2-read-this-before-any-table-below }

All 321 Grok replies have a cached-token count above zero, and all 524 GPT replies have a count of
zero. That isn't proof that Grok caches prompts and GPT doesn't. Our collector writes `0` when the
API returns `cached_tokens: 0`, and it writes the same `0` when the field is missing from the
reply. We didn't save the original usage data, so the logs can't tell us which one happened. That
applies to every `0.00%` in the tables below.

??? note "How the collector handles a missing field"

    `tokens.cached` has a value in all 288 rows of every run, so there's no gap in the logs to
    show where the field was missing. In
    [the adapter](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/foundry_live.py#L944-L956),
    `_usage_from_response` reads `usage.prompt_tokens_details.cached_tokens` and caps it at the
    number of input tokens. The helper it uses, `_nested_usage_field`, returns `0.0` when the
    field isn't there.

    We also kept the answers on the local machine, in `raw_outputs/outputs.jsonl`. That file has
    `content`, `model`, `output_sha256`, `pass`, `repeat_idx` and `task_id`, but it leaves out the
    original `usage` object, so it can't settle the question either.

## 3. Results from the three runs { #3-what-the-traces-show }

### 3-1. Comparing the model across repeats { #3-1-the-backend-did-not-change-between-repeats }

We compared the model named in the replies (`pricing.resolved_model`) across the repeats of each
task. A group in this table is one task in one router mode in one run. We left out the direct
calls, because there we name the model ourselves.

| Run | Cost | Balanced | Quality | Groups where the model changed |
| --- | ---: | ---: | ---: | ---: |
| 11 (VOID) | 24/24 same | 23/23 same | 24/24 same | 0 |
| 12 | 23/23 same | 23/23 same | 23/23 same | 0 |
| 13 | 24/24 same | 24/24 same | 24/24 same | 0 |

There were 216 groups in all (24 tasks × 3 modes × 3 runs). Four of them got no reply, and in the
other 212 the model was the same every time. For 206 of those we have all three replies. The
remaining six have only one or two: three groups in experiment 11, two in experiment 12 and one in
experiment 13. This check only uses model names, so the ambiguous zeros don't affect it.

### 3-2. Share of input recorded as cached { #3-2-recorded-cache-ratio-per-arm }

For each route we added up the cached tokens in its HTTP 200 replies and divided by the input
tokens in the same replies. A long prompt therefore counts for more than a short one, and the
result doesn't tell you how many requests used a cache. For experiment 12 as a whole,
`result.cache` in the [published data](/foundry-cost-aware-model-routing/assets/03d/published.json)
has 24,631 cached tokens out of 57,742 input tokens, or 42.66%.

| Route | 11 (VOID) | 12 | 13 |
| --- | ---: | ---: | ---: |
| Cost | 93.11% | 96.47% | 97.01% |
| Balanced | 81.23% | 81.32% | 0.00% |
| Quality | 0.00% | 0.00% | 0.00% |
| Direct | 0.00% | 0.00% | 0.00% |
| Whole run | 41.24% | 42.66% | 23.02% |
| Share of input tokens from replies with a zero count | 57.01% | 56.33% | 76.27% |

The last row shows that in every run more than half of the input tokens came from replies with a
zero count. Every Cost reply came from Grok, while Balanced had a mix of Grok and GPT in
experiments 11 and 12. To compare the two modes on the same model, we looked at the Grok replies by
themselves.

### 3-3. Comparing Grok replies only { #3-3-holding-the-backend-fixed }

In experiment 12 the overall share was 81.32% for Balanced and 96.47% for Cost. If we count only
the Grok replies, Balanced comes out higher, at 99.10%. Cost stays at 96.47%, because Grok wrote
all of its replies. The GPT replies had pulled the overall Balanced figure down, since they added
input tokens but no recorded cached tokens.

<figure markdown="span">
  ![Grok replies only. In experiment 11 (VOID), 93.11% of input tokens were recorded as cached for Cost and 99.41% for Balanced. In experiment 12 the figures were 96.47% for Cost and 99.10% for Balanced.](/foundry-cost-aware-model-routing/assets/prompt-cache/backend-fixed.en.svg)
  <figcaption>In the two runs where Grok answered in both modes, Balanced has the higher share. Experiment 13 isn't on the chart, because none of its Balanced replies came from Grok.</figcaption>
</figure>

??? note "Reply counts by model and token totals for Grok"

    | Run | Grok replies with a count above zero | Cached / input, Grok only | GPT replies with a zero count |
    | --- | ---: | ---: | ---: |
    | 11 (VOID) | 125/125 | 95.93% | 156 |
    | 12 | 125/125 | 97.68% | 152 |
    | 13 | 71/71 | 97.01% | 216 |

    | Run | Route | Grok share of replies | Cached / input, Grok only |
    | --- | --- | ---: | ---: |
    | 11 (VOID) | Cost | 69/69 (100%) | 12,980 / 13,941 (93.11%) |
    | 11 (VOID) | Balanced | 56/68 (82.35%) | 11,220 / 11,287 (99.41%) |
    | 12 | Cost | 68/68 (100%) | 13,185 / 13,667 (96.47%) |
    | 12 | Balanced | 57/69 (82.61%) | 11,446 / 11,550 (99.10%) |
    | 13 | Cost | 71/71 (100%) | 14,005 / 14,436 (97.01%) |

    The rest of the Balanced replies in experiment 11 came from `gpt-5.4` (13.24%) and `gpt-5.5`
    (4.41%). Both models were recorded at 0.00%.

### 3-4. Comparing Balanced in experiments 12 and 13 { #3-4-experiment-12-13-where-the-balanced-composition-turned-over }

Experiment 13 ran on August 14, eight days after experiment 12. We sent the Balanced requests to
the same deployment, but a different set of models answered.

| Balanced replies | Experiment 12 | Experiment 13 |
| --- | ---: | ---: |
| `grok-4-1-fast-reasoning` | 82.61% | None |
| `gpt-5.4` and `gpt-5.5` | 13.04% and 4.35% | None |
| `gpt-5.6-sol` and `gpt-5.6-terra` | None | 83.33% and 16.67% |
| Recorded cached / input | 81.32% | 0.00% |

Cost got only Grok replies in both runs, and its share went from 96.47% to 97.01%. For Balanced,
the models and the recorded share changed together. The logs can't tell us whether less of the
input was reused, whether the API stopped reporting it, or whether something else was behind both
changes.

### 3-5. Recorded share by repeat { #3-5-within-the-three-repeats }

The requests went out in a fixed order. We sent one task through all four routes, did that twice
more and then moved on to the next task. This table splits the Cost replies by repeat. Grok wrote all of
them in every run, so the model is the same throughout.

| Run | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| 11 (VOID) | 83.64% | 95.67% | 100.00% |
| 12 | 89.61% | 100.00% | 100.00% |
| 13 | 90.79% | 100.00% | 100.00% |

<figure markdown="span">
  ![Cost mode by repeat. The share of input tokens recorded as cached was above 83% on the first repeat and reached 100% by the third in all three runs.](/foundry-cost-aware-model-routing/assets/prompt-cache/repeat-progression.en.svg)
  <figcaption>In every run the share was higher on repeats 2 and 3 than on repeat 1. Even the first request of each run had 149 of its 155 input tokens recorded as cached, so the chart doesn't show an empty cache filling up.</figcaption>
</figure>

??? note "Which tasks and repeats we counted"

    We compared repeat 2 with repeat 1 for each task where both Cost requests got an HTTP 200
    reply. The recorded share didn't go down for any task.

    | Run | Tasks compared | Higher | Same | Lower |
    | --- | ---: | ---: | ---: | ---: |
    | 11 (VOID) | 22 | 11 | 11 | 0 |
    | 12 | 23 | 10 | 13 | 0 |
    | 13 | 23 | 10 | 13 | 0 |

    The tasks left out had a timeout. In experiment 11 they were `toll-schedule` (repeat 1) and
    `dedupe-stable` (repeat 2), in experiment 12 `toll-schedule` (all three repeats) and in
    experiment 13 `align-frames` (repeat 1).

    We also looked at every task Grok answered, counting Cost and Balanced separately. This table
    shows how many had their whole input recorded as cached (`cached == input`) in every reply that
    arrived on repeats 2 and 3.

    | Run | At least one of the two replies arrived | Both replies arrived |
    | --- | ---: | ---: |
    | 11 (VOID) | 40/43 | 38/40 |
    | 12 | 41/42 | 40/41 |
    | 13 | 24/24 | 24/24 |

    In four cases only one of the two replies arrived, and in three of those the whole input was
    recorded as cached. There are also 275 attempts (the same task, route and repeat) that got a
    reply in both experiment 11 and experiment 12. The `cached` count was identical in 266 of them,
    and the logs don't explain why.

## 4. What to log before counting on a discount { #4-three-things-this-cannot-settle }

For each request, log the deployment you asked for, the model that answered, the number of input
tokens and whether the reply included a cached-token count at all. Keep a missing count separate
from a zero. To watch a cache warm up you have to start with a cold one, and to compare prices you
need the cached-input rate of the model that answered.

We didn't set up a cold start for these runs or recheck the rates for this page. The logs don't
show whether you'd get a discount, why the router picked a model, or whether routing helps or hurts
caching.

## 5. What the client sends { #5-no-cache-hint-mechanism-in-this-repository }

The client reads cached-token counts from the replies and does nothing to influence them. It sends
no `prompt_cache_key`, no session hint and no preference for which model should answer. The request
order is fixed to make the sequence repeatable, and it isn't a cache setting.
[How routing works](concept.md) covers who picks the model and when.

??? note "What each request contains"

    Both [request paths](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/foundry_live.py#L587-L622)
    send plain messages with a role and content, and neither adds a cache prefix.

    - OpenAI-compatible chat completions get `model`, `messages` and `max_completion_tokens`, plus
      `temperature` if one is set. We didn't set it in these runs, so the service default applied.
    - Azure AI Model Inference, for partner deployments, gets `model`, `messages` and `max_tokens`.

    Neither path adds `user`, `safety_identifier`, `metadata`, `store`, `extra_headers`,
    `extra_body` or custom `default_headers`. The plan's `seed.random_seed` goes into `plan_hash`,
    and [a test](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/tests/test_run_plan_field_readers.py#L371-L387)
    checks that it never reaches the model API.

## 6. Scope and offline checks { #6-scope }

The prompts are [24 Python 3.12 tasks we wrote ourselves](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/tasks.jsonl).
They cover five task types and three difficulty levels, and they're MIT licensed. We rated the risk
of overlap with training data as low. The tasks share four system prompts, used by 11, 5, 4 and 4
of them. The inputs were short, at 143–359 tokens for each request that got a reply.

All three runs used one tenant in one region. Experiments 11 and 12 ran on August 6, 2026, 13 days
before we reread the logs, and experiment 13 ran on August 14, five days before. `measured=true`
refers to the original calls, and `evidence_tier=directional` means the sample is too small to show
more than a direction. We recalculated the share for each whole run, and it matched the saved
`summary.json` to four decimals: 41.2378% for experiment 11, 42.6570% for experiment 12 and
23.0228% for experiment 13.

The [data behind the charts](/foundry-cost-aware-model-routing/assets/prompt-cache/published.json)
has token totals, reply counts, run IDs and log hashes, but no prompts or answers. The command
below works offline. It checks that both charts match that file and that the numbers in them appear
on this page. Recalculating the totals from scratch takes the saved logs, which stay on our
machine.

```bash
python -m pytest -q tests/test_build_prompt_cache_charts.py
```

To rebuild the four SVG files (two charts in two languages) from the public data and print their
values, run `python scripts/build_prompt_cache_charts.py --charts-only` in a clean checkout.

## Building it with the Foundry API {#foundry-api}

This sample does what section 4 suggests and keeps a missing count separate from a zero. It sends one
task to each deployment three times. When a reply has no cached-token count, `cached_tokens` returns
`None` instead of 0.

```python title="samples/foundry/cache_tokens.py"
--8<-- "samples/foundry/cache_tokens.py:cache"
```

```bash
# Free, on the stand-in server
python samples/foundry/cache_tokens.py

# Makes 6 calls to your Azure deployments (billed)
python samples/foundry/cache_tokens.py --live
```

```text title="Output from the stand-in server"
model-router-cost
  1  grok-4-1-fast-reasoning  input 166  cached 0
  2  grok-4-1-fast-reasoning  input 166  cached 166
  3  grok-4-1-fast-reasoning  input 166  cached 166
gpt-5.4
  1  gpt-5.4  input 166  cached not reported
  2  gpt-5.4  input 166  cached not reported
  3  gpt-5.4  input 166  cached not reported

These token counts are made up by the offline stand-in. Azure didn't report them.
```

`cached 0` means the reply said zero, and `not reported` means it didn't give a count. These replies come
from a stand-in server on your own machine, which leaves the count out for `gpt-5.4` on purpose to show
both cases. It makes up the token counts too, so this output doesn't show what Grok or `gpt-5.4` would
report on Azure.

Azure OpenAI models [only cache prompts of 1,024 tokens or more](https://learn.microsoft.com/azure/foundry/openai/how-to/prompt-caching),
and the 24 tasks have 143–359 input tokens, so don't expect cached tokens from a GPT deployment on
these tasks. That doesn't settle the question in section 2, though. Our logs can't show whether a zero
came from the API or our collector filled it in.

The full file is [`cache_tokens.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/cache_tokens.py).
[Foundry API sample code](foundry-samples.md) lists what to set up before you run it.
