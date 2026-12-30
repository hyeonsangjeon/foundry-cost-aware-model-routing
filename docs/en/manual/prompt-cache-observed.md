# Does the same model mean a prompt cache hit? { #prompt-cache-observed-in-the-sealed-runs }

We saw **no backend switches in 212 groups of requests** to Model Router.
But a model name can’t tell us whether the model reused a prompt. And a zero
in our cache log can mean either “nothing reused” or “nothing reported.”

The first request of each run is a good example. We asked `model-router-cost`
to write `span_gaps`, a Python function that turns `[2, 5, 9]` into `[3, 4]`.
`grok-4-1-fast-reasoning` answered. **149 of 155 input tokens were already
marked as cached** before we had repeated anything in that run.

## 1. What we measured { #1-what-this-is }

On **August 19, 2026**, we went back to the sealed `traces.jsonl` files from three paid
Foundry runs. We sent **no new requests**. This is a **post-hoc observation**:
none of the preregistrations predicted or tested caching. It changes none of the
[published routing results](routing-measured-results.md).

| Strategy | Requested deployment | Backends in HTTP 200 responses across the three runs | Rows |
| --- | --- | --- | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` only | 208 |
| `router-balanced` | `model-router` | Grok, `gpt-5.4`, `gpt-5.5`, `gpt-5.6-sol`, `gpt-5.6-terra` | 209 |
| `router-quality` | `model-router-quality` | `gpt-5`, `gpt-5.5`, `gpt-5.6-sol` | 212 |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` without a router | 216 |

Each run had 24 tasks × 4 strategies × 3 repeats = 288 attempts, one trace row
per attempt. We used **845 of 864 rows**. The other 19 were HTTP 408 timeouts
with zero input tokens. We included HTTP 200 replies even when there was no
code to grade, because the question here is about token reporting.

[Experiment 11 (VOID)](../lab-notebook/11-router-modes-void.md) failed on two
independent grounds: Quality’s grading coverage was 79.2%, below 90%, and 43.4%
of cells were unpriced. We can read its token counters without reinstating
the comparison. [Experiment 12](../lab-notebook/12-router-modes-measured.md)
fixed both problems. [Experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md)
raised the read timeout and left 12 Balanced replies unpriced.

## 2. What a zero can hide { #2-read-this-before-any-table-below }

All **321 Grok rows** recorded a positive cached-token count. All **524 GPT
rows** recorded zero. That split is real in the logs, but it doesn’t establish
that one family caches prompts and the other doesn’t.

Our collector writes `0` both when the API returns `cached_tokens: 0` and when
the field is **absent**. Every `0.00%` below is a recorded value, not proof of a
cache miss. The original usage payloads weren’t saved, so we can’t separate the
two cases now.

??? note "How the collector handles missing fields"

    All three runs have a non-null `tokens.cached` in 288/288 trace rows. In
    [the adapter](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/foundry_live.py#L944-L956),
    `_usage_from_response` reads `usage.prompt_tokens_details.cached_tokens`
    through `_nested_usage_field`, which defaults to `0.0`, and caps the count
    at the number of input tokens.

    The local `raw_outputs/outputs.jsonl` retains `content`, `model`,
    `output_sha256`, `pass`, `repeat_idx` and `task_id`, not the original
    `usage` object. Even with that file, we couldn’t recover field presence.

## 3. What changed between requests? { #3-what-the-traces-show }

### 3-1. Same task, same backend within a run { #3-1-the-backend-did-not-change-between-repeats }

For each run, task and router strategy, we compared `pricing.resolved_model`
across the replies we received. The direct deployment isn’t part of this check.

| Run | Cost | Balanced | Quality | Groups that switched |
| --- | ---: | ---: | ---: | ---: |
| 11 (VOID) | 24/24 same | 23/23 same | 24/24 same | 0 |
| 12 | 23/23 same | 23/23 same | 23/23 same | 0 |
| 13 | 24/24 same | 24/24 same | 24/24 same | 0 |

Of 216 planned groups, four had no successful replies. Of the other **212**,
**206** had all three replies. Six had fewer: three in 11 (VOID), two in 12,
one in 13. Counting only complete groups still gives **zero switches**.
This check uses names, so missing cache fields can’t change it.

### 3-2. Recorded share of input tokens { #3-2-recorded-cache-ratio-per-arm }

For each group of HTTP 200 rows, we divide **the sum of cached tokens by the
sum of input tokens**. It’s not an average of row percentages or a percentage of
requests that hit a cache. In [experiment 12’s published data](/foundry-cost-aware-model-routing/assets/03d/published.json),
for example, `result.cache` gives **24,631 / 57,742 = 42.66%**.

| Strategy | 11 (VOID) | 12 | 13 |
| --- | ---: | ---: | ---: |
| Cost | 93.11% | 96.47% | 97.01% |
| Balanced | 81.23% | 81.32% | 0.00% |
| Quality | 0.00% | 0.00% | 0.00% |
| Direct premium | 0.00% | 0.00% | 0.00% |
| Whole run | 41.24% | 42.66% | 23.02% |
| Input tokens from rows recording zero cached tokens | 57.01% | 56.33% | 76.27% |

In every run, **more than half the denominator** comes from rows with the
ambiguous zero. To compare Cost and Balanced, we tried holding the backend fixed.

### 3-3. The comparison reverses on Grok alone { #3-3-holding-the-backend-fixed }

In experiment 12, Balanced looks lower than Cost overall: 81.32% versus 96.47%.
Keep only replies from **the same Grok model** and Balanced is higher:
**99.10% versus 96.47%**. The GPT rows added input tokens to the Balanced
denominator without adding any recorded cached tokens.

<figure markdown="span">
  ![Grok only: Cost and Balanced recorded 93.11% and 99.41% in experiment 11 (VOID), then 96.47% and 99.10% in experiment 12.](/foundry-cost-aware-model-routing/assets/prompt-cache/backend-fixed.en.svg)
  <figcaption>Balanced recorded the higher fraction in both runs with Grok replies in both modes. Experiment 13 has no Balanced bar because none of its Balanced replies came from Grok.</figcaption>
</figure>

??? note "Backend counts and the token sums behind the chart"

    | Run | Grok rows with a positive count | Cached / input on Grok | GPT rows recording zero |
    | --- | ---: | ---: | ---: |
    | 11 (VOID) | 125/125 | 95.93% | 156 |
    | 12 | 125/125 | 97.68% | 152 |
    | 13 | 71/71 | 97.01% | 216 |

    | Run | Strategy | Grok share of replies | Cached / input on Grok |
    | --- | --- | ---: | ---: |
    | 11 (VOID) | Cost | 69/69 (100%) | 12,980 / 13,941 (93.11%) |
    | 11 (VOID) | Balanced | 56/68 (82.35%) | 11,220 / 11,287 (99.41%) |
    | 12 | Cost | 68/68 (100%) | 13,185 / 13,667 (96.47%) |
    | 12 | Balanced | 57/69 (82.61%) | 11,446 / 11,550 (99.10%) |
    | 13 | Cost | 71/71 (100%) | 14,005 / 14,436 (97.01%) |

    In 11 (VOID), `gpt-5.4` and `gpt-5.5` accounted for the remaining 13.24%
    and 4.41% of Balanced replies. Both recorded 0.00%.

### 3-4. Eight days later, Balanced used different models { #3-4-experiment-12-13-where-the-balanced-composition-turned-over }

| Balanced replies | Experiment 12 | Experiment 13 |
| --- | ---: | ---: |
| `grok-4-1-fast-reasoning` | 82.61% | None |
| `gpt-5.4` and `gpt-5.5` | 13.04% and 4.35% | None |
| `gpt-5.6-sol` and `gpt-5.6-terra` | None | 83.33% and 16.67% |
| Recorded cached / input | **81.32%** | **0.00%** |

Cost stayed entirely on Grok and moved only from 96.47% to 97.01%. In Balanced,
the model mix and the recorded ratio changed together. The traces can’t tell us
whether reuse changed, reporting changed or another factor affected both.

### 3-5. Even the first request logged cached tokens { #3-5-within-the-three-repeats }

We sent requests in fixed order: task, then repeat, then strategy. For Cost,
all replies in every run came from Grok. Here’s the recorded fraction by repeat.

| Run | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| 11 (VOID) | 83.64% | 95.67% | 100.00% |
| 12 | 89.61% | 100.00% | 100.00% |
| 13 | 90.79% | 100.00% | 100.00% |

<figure markdown="span">
  ![In Cost mode the third repeat reached 100% recorded cached input in all three runs, starting above 83% on repeat one.](/foundry-cost-aware-model-routing/assets/prompt-cache/repeat-progression.en.svg)
  <figcaption>Later requests recorded more cached input. Even the first call had 149 of 155 tokens marked cached, so this isn’t a measurement of warming an empty cache.</figcaption>
</figure>

??? note "Which tasks and repeats count?"

    Compare repeat 2 with repeat 1 only when both Cost calls returned HTTP 200.
    No task’s recorded fraction went down.

    | Run | Tasks compared | Higher | Same | Lower |
    | --- | ---: | ---: | ---: | ---: |
    | 11 (VOID) | 22 | 11 | 11 | 0 |
    | 12 | 23 | 10 | 13 | 0 |
    | 13 | 23 | 10 | 13 | 0 |

    Timeouts excluded `toll-schedule` (repeat 1) and `dedupe-stable` (repeat 2)
    in 11 (VOID), `toll-schedule` (all three) in 12 and `align-frames`
    (repeat 1) in 13.

    Across **both** router modes that used Grok, we also counted task–strategy
    pairs with `cached == input` on every available reply from repeats 2 and 3.

    | Run | At least one later reply available | Both later replies required |
    | --- | ---: | ---: |
    | 11 (VOID) | 40/43 | 38/40 |
    | 12 | 41/42 | 40/41 |
    | 13 | 24/24 | 24/24 |

    Four pairs had only one of those two replies; three of the four met the
    condition. The first two runs also recorded identical `cached` counts on
    266 of 275 cells they had in common. The traces don’t explain the overlap.

## 4. What to record before relying on a discount { #4-three-things-this-cannot-settle }

Keep the requested deployment, returned model, input count and whether the
provider **supplied** a cache count. Record a missing field separately from zero.
For a warm-up test, establish a cold starting state first. For a price comparison,
verify the cached-input rate for the backend that actually answered.

We didn’t establish that starting state or recheck the rates for this analysis.
These observations say nothing about a guaranteed discount, why the router chose
a backend, or whether routing helps or hurts caching.

## 5. Did the client ask for the same backend? { #5-no-cache-hint-mechanism-in-this-repository }

No. The client reads cache counts from the reply. It sends no `prompt_cache_key`,
session hint or backend preference. The fixed request order makes the sequence
repeatable; it isn’t a cache control. See [core concepts](concept.md).

??? note "Check the outbound requests"

    The [two request paths](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/foundry_live.py#L587-L622)
    use plain role and content messages, without a cache prefix.

    - OpenAI-compatible chat completions: `model`, `messages`, `max_completion_tokens`,
      plus `temperature` only if supplied. These runs used the service default.
    - Azure AI Model Inference for partner deployments: `model`, `messages`, `max_tokens`.

    Neither path adds `user`, `safety_identifier`, `metadata`, `store`,
    `extra_headers`, `extra_body` or custom `default_headers`.
    [The request test](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/tests/test_run_plan_field_readers.py#L371-L387)
    checks that `seed.random_seed` affects `plan_hash` but never reaches the model API.

## 6. Scope and offline checks { #6-scope }

The [24 original tasks](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/tasks.jsonl)
cover five Python 3.12 task types and three difficulty levels (MIT, low assessed
contamination risk). They shared just **four system prompts** across 11, 5, 4
and 4 tasks. Inputs were short: **143–359 tokens** per successful request.

One tenant, one region, two runs on August 6 and one on August 14, 2026. The
re-read came 13 and five days later respectively. `measured=true` describes
the source calls; `evidence_tier=directional` describes the limits of this sample.
The ratios matched `summary.json` to four decimals: **41.2378%** for 11 (VOID),
**42.6570%** for 12 and **23.0228%** for 13.

The [chart data](/foundry-cost-aware-model-routing/assets/prompt-cache/published.json)
provides integer aggregates, run IDs and trace hashes, not prompts or answers.
The following check compares both charts and their values with the published
files offline. Recomputing the aggregates from scratch requires the local sealed traces.

```bash
python -m pytest -q tests/test_build_prompt_cache_charts.py
```

To regenerate the four localized SVGs from the public data and print the values,
use `python scripts/build_prompt_cache_charts.py --charts-only` in a clean checkout.
