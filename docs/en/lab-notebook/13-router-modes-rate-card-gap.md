# 13 Running the comparison again with a longer timeout

In [experiment 12](12-router-modes-measured.md), 11 of the 288 attempts timed out. For
experiment 13 we raised the read timeout from 90 to 180 seconds and sent the same tasks again.
Timeouts dropped to one, and all four routes passed all 24 tasks. But 12 of the Balanced replies
came from `gpt-5.6-terra`, which wasn't in our rate card, so we couldn't work out what they cost.

## Pass rate and cost

We sent 24 Python tasks through four routes, three times each, for 288 attempts in all. A task
counts as passed when at least two of its three attempts pass the checks.

The one timeout was on `align-frames`, a task that joins two streams at matching timestamps.
The first request to `model-router-cost` timed out after 180.0968 seconds. The other two
attempts got answers from `grok-4-1-fast-reasoning`, and both passed. That's why the task pass
rate is still 24/24 (100%) on every route. Grading coverage counts attempts, so it is
287/288 (99.65%).

| Route | Requested deployment | Models that answered | Grading coverage | Calculated cost |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` 71 | 71/72 (98.6%) | $0.075117 |
| `router-balanced` | `model-router` | `gpt-5.6-sol` 60, `gpt-5.6-terra` 12 | 72/72 (100%) | $1.327674 (60 replies only) |
| `router-quality` | `model-router-quality` | `gpt-5.6-sol` 72 | 72/72 (100%) | $1.405974 |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` 72 | 72/72 (100%) | $1.387830 |

All 72 Balanced answers were graded, but only 60 could be priced. Because the cost of
**the other 12 (16.7%) is unknown**, we don't give a saving or a cost per passed task for
Balanced. The four-route total of $4.196595, against a budget of $20.00, leaves those 12 calls
out too. Costs here are recorded usage multiplied by our rates. We haven't checked them against
an Azure invoice. The Cost total is slightly too low, because
[the tokens in Grok's answers are missing from our records](09-live-routing-proof.md#zero-output-tokens-and-a-missing-router-charge).

## Comparing the models behind Balanced {#the-models-behind-balanced-changed}

On August 6, in experiment 12, Grok wrote 57 of the 69 Balanced replies and `gpt-5.4` and
`gpt-5.5` wrote the other 12. Eight days later, in experiment 13, we sent 72 requests to the same
deployment and every reply came from the GPT-5.6 family. None came from Grok.

Both runs used the same prompts, deployments, call order and rate card. The plans also list the
same `random_seed`, although the client doesn't send it to the API. Waiting longer lets slower
answers arrive, but it doesn't explain why Foundry chose other models, and the logs don't say.

The mode name alone wasn't much help in predicting cost, either. Balanced cost $0.305492 in
experiment 12. In experiment 13, just the 60 replies we could price came to $1.327674. Since
12 replies are missing from that figure, we can't say how much the total changed.

## Adding the missing models to a new rate card {#the-model-missing-from-the-rate-card}

At first we thought Azure didn't sell `terra`. When we looked again, its public rates had been in
effect since July 1, 2026, 44 days before the run. The gap was ours. We had built the rate card
from the router's candidate list and the premium model we call directly, so it had `gpt-5.6-sol`
but not `gpt-5.6-terra` or `gpt-5.6-luna` from the same family. The router can answer with a model
you haven't deployed yourself.

The [August 5 card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)
used in experiment 13 is unchanged, because we need it to replay the results. We made a separate
[August 15 card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router-2026-08-15.yaml)
and added the missing models as seven entries. We also rechecked the 61 retail meters behind the
original 23 entries, and all of them matched.

We now look for missing rates at two points.

| When | How |
| --- | --- |
| Before a run | A [test](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/tests/test_deployed_set_coverage.py) compares the [saved deployment list](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/tenant-deployments-2026-08-15.yaml) with the rate card. |
| After a reply | If the model that answered has no rate, `composite_cost` leaves the cost empty (`cost_usd=null`). A model we never deployed, like `terra`, only shows up at this point. |

??? note "What the new card adds and what it leaves out"

    Checking the account's deployments by exact model name turned up five more gaps. The card
    listed DeepSeek V3.1 and V3.2, but the deployed model was `DeepSeek-V4-Pro`. `Kimi-K2.6`,
    `Mistral-Large-3`, `Cohere-command-a-plus-05-2026` and `Phi-4-reasoning` were missing as well.
    None of these answered the 12 requests we couldn't price.

    We left `text-embedding-3-large` out on purpose. The region has no GlobalStandard meter for
    it, and an embedding model has no output tokens, while each entry in the card needs both an
    input and an output rate. The deployment list records the reason.

    [#104](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/104) added the
    card and [#105](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/105)
    added the deployment check. You can run the check offline with
    `python -m pytest -q tests/test_deployed_set_coverage.py`.

??? note "Predictions and results"

    The [preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d3-router-modes.md)
    predicted that every call could be priced, and 12 could not. The costs we could calculate came
    out in the predicted order: Cost, Balanced, direct premium, then Quality. With part of the
    Balanced cost missing, we don't treat that as a final ranking. The run summary marks Balanced
    with `cost_complete=false` and `savings_claim_allowed=false`.

    At the August 15 rates, the 12 calls would cost $0.0356982 (2.69%), bringing Balanced to
    $1.3633722. Those rates weren't part of the experiment 13 plan, so treat this as a reference
    figure. The saved results don't include it.

    The summary's `savings_pct` of 94.7% compares Cost with Quality, among the routes whose cost
    is complete. In experiment 12, 95.2% compares Cost with direct premium and 95.8% compares Cost
    with Quality. Match [what is being compared](../manual/glossary.md) before putting these
    numbers side by side.

??? note "Timeout settings and checks for experiment 13 (run 03D-3)"

    - Following the [timeout proposal](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md),
      we changed the operator's local settings from 90 to 180 seconds for reads and from 120 to
      240 seconds overall. [#101](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/101)
      made the client apply the read timeout from the settings. The overall value is only recorded
      and never stops a call. The repository defaults are still 90 and 120. Experiment 12 ran with
      settings equal to the client's original defaults, so its results aren't affected.
    - The changed plan needed a new approval. Preregistration commit `454c8159` predates the
      August 14, 2026 run `20260814T141510Z`, and `plan_hash sha256:33821119…6b0b50` matches the
      run manifest. Calls used keyless Microsoft Entra ID and went in task, repeat, route order.
      The only generation setting taken from the plan was `max_output_tokens=8192`. Temperature
      stayed at the service default, which wasn't recorded.
    - Overall grading coverage rose from 96.18% in experiment 12 to 99.65% (287/288), with one
      HTTP 408 and no HTTP 429s. No route fell below 90%, and no budget or retry limit voided the
      run. The 4.17 percentage point gap in pass rate from experiment 12 is gone, which fits the
      explanation that timeouts caused it. The models changed too, so this run doesn't isolate the
      effect of waiting longer.
    - This is one run in one tenant and one region (`measured=true`, `evidence_tier=directional`).
      With the saved traces and rate card on the local machine,
      `cost-router measure replay --run <run-directory>` reproduces the summary byte for byte. The
      answers themselves aren't public. The run keeps `output_sha256` so they can be verified.

## Building it with the Foundry API {#foundry-api}

You set the read timeout when you create the client, as in the
[code on the experiment 09 page](09-live-routing-proof.md#foundry-api). The sample waits up to 180 seconds
for a reply, as we did in experiment 13, unless you change that with `--read-timeout`. It sends a request
again after a rate limit (HTTP 429) or a server error (5xx), but not after a timeout, because Azure may
still finish that request and bill it. We followed the same rule in the experiments.

```python title="samples/foundry/timeout_and_retry.py"
--8<-- "samples/foundry/timeout_and_retry.py:retry"
```

```bash
# Free, on the stand-in server
python samples/foundry/timeout_and_retry.py

# Calls your Azure deployment (billed)
python samples/foundry/timeout_and_retry.py --live --read-timeout 180
```

```text title="Output from the stand-in server"
Offline replies. Nothing is sent to Azure (measured=false).

Making 1 call to offline-busy, with up to 4 retries.
HTTP 429, sending it again in 0.5 s
offline-busy answered in 0.2 s

Making 1 call to offline-slow, with up to 4 retries.
No answer within the read timeout. It may still be billed, so we don't resend it.
```

The stand-in server on your own machine causes both errors on purpose, so this isn't a log from
experiment 13. That run had no HTTP 429s.

When the model that answered isn't on the rate card, `calculate_cost.py` prints `unknown` instead of 0.
The first command below tries to price a reply from `gpt-5.6-terra` with the August 5 card we used in
experiment 13. In that experiment the router chose `gpt-5.6-terra` itself. The stand-in server never does,
so the command asks for it with `--direct`.

??? example "The code that leaves the cost empty when there's no rate"
    ```python title="samples/foundry/calculate_cost.py"
    --8<-- "samples/foundry/calculate_cost.py:price"
    ```

```bash
# Free, on the stand-in server
python samples/foundry/calculate_cost.py --direct gpt-5.6-terra \
  --card samples/pricing/foundry-ext-router.yaml

# Calls your router deployment on Azure (billed)
python samples/foundry/calculate_cost.py --live
```

```text title="Output from the stand-in server"
Offline replies. Nothing is sent to Azure (measured=false).

answered: gpt-5.6-terra
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
cost:     unknown, because the card is missing a rate for gpt-5.6-terra
```

The token counts are made up, but the cost is unknown for the same reason it was for the 12 Balanced
replies in experiment 13. Without `--card` the sample uses the August 15 card, which has a rate for `terra`,
and prints a cost. Both files,
[`timeout_and_retry.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/timeout_and_retry.py)
and [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py),
are on GitHub, and the setup steps are in [Foundry API sample code](../manual/foundry-samples.md).

After experiment 13 we also checked whether the model and the recorded cache tokens
change when the same prompt is sent again. We reread the saved logs without making new calls and wrote
up the results in [Checking prompt caching in the saved logs](../manual/prompt-cache-observed.md).
