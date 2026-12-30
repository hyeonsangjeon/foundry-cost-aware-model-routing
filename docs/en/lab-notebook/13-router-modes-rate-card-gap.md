# 13 All 24 tasks passed, but 12 prices were missing

We doubled the read timeout from 90 to 180 seconds. Timeouts fell from
**eleven to one**. What we hadn’t expected was a new name in the replies:
`gpt-5.6-terra` answered **12 Balanced requests**, and our approved rate card
had no entry for it.

## One timeout, no lost task

On `align-frames`, the task was to join two streams at matching timestamps.
The first request to `model-router-cost` timed out after 180.0968 seconds.
The next two replies came from `grok-4-1-fast-reasoning` and passed. Two
passes in three tries were enough.

We repeated [experiment 12’s workload](12-router-modes-measured.md): 24 Python
tasks, three attempts per task and strategy. **Task pass rate was 24/24 (100%)
for each strategy.** Grading coverage counts attempts instead: 287/288 (99.65%).

| Strategy | Requested deployment | Backends in replies | Grading coverage | Priced amount |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` 71 | 71/72 (98.6%) | $0.075117 |
| `router-balanced` | `model-router` | `gpt-5.6-sol` 60, **`gpt-5.6-terra` 12** | 72/72 (100%) | **$1.327674 partial** |
| `router-quality` | `model-router-quality` | `gpt-5.6-sol` 72 | 72/72 (100%) | $1.405974 |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` 72 | 72/72 (100%) | $1.387830 |

All 72 Balanced answers were graded, but only 60 could be priced. **12/72
(16.7%) were unpriced**, not free. That makes Balanced **cost-incomplete**:
no savings claim or cost-per-pass comparison for this arm. No other arm had an
unpriced reply. The **$4.196595** sum against a $20.00 budget excludes those
12 calls and is not an Azure invoice.

## Same deployment, different models

Eight days earlier, 57 of 69 replies from the **same** Balanced deployment
came from Grok. The other 12 were `gpt-5.4` and `gpt-5.5`. This time **not one**
came from Grok. Every reply came from the GPT-5.6 family.

The prompts, requested deployments, fixed dispatch order and rate card were
unchanged. The plan even listed the same `random_seed`, but the client never
sent it to the API. A longer wait changes which answers can arrive in time.
It doesn’t tell us why Foundry returned a different mix of models.

That’s why a mode name isn’t a price. Experiment 12’s Balanced total was
$0.305492. In this run, **the 60 replies we could price alone** came to
$1.327674. We can’t turn those figures into a change in total cost.

## The missing price was in our file

At first we thought Azure didn’t list `terra` for purchase. Its retail meters
had actually been effective since **July 1, 2026**, 44 days before the run.
We’d listed the router candidates and the premium deployment we used directly.
That covered `gpt-5.6-sol`, but not its siblings `gpt-5.6-terra` and `gpt-5.6-luna`.
We hadn’t deployed `terra` ourselves, yet the router could return it.

We kept the [approved card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router.yaml)
unchanged for replay. A [new card dated August 15](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router-2026-08-15.yaml)
adds seven entries. All **61 retail meters** behind the original 23 entries
still matched. What changed was the list of models, not their rates.

| When can we catch a gap? | What we now check |
| --- | --- |
| Before a run | A [test](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/tests/test_deployed_set_coverage.py) checks the [saved deployment list](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/tenant-deployments-2026-08-15.yaml) against the card. |
| After a reply | If a backend outside that list has no rate, `composite_cost` withholds the amount (`cost_usd=null`). Only this second check could have caught `terra`. |

??? note "Five more omissions and one deliberate exception"

    The card listed DeepSeek V3.1 and V3.2. Our account actually ran
    `DeepSeek-V4-Pro`. Checking exact names also turned up `Kimi-K2.6`,
    `Mistral-Large-3`, `Cohere-command-a-plus-05-2026` and `Phi-4-reasoning`.
    These five weren’t the backends in the missing 12 calls.

    We deliberately left `text-embedding-3-large` unpriced. The region had
    no GlobalStandard meter for it, and embeddings have no output tokens to
    fit a card requiring both input and output. The deployment list documents
    this exception. See [#104](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/104)
    for the new card and [#105](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/105)
    for the deployment check. The check runs offline with
    `python -m pytest -q tests/test_deployed_set_coverage.py`.

??? note "Which numbers belong to this run?"

    The [preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d3-router-modes.md)
    predicted zero unpriced calls. That was wrong. The priced subtotals followed
    the predicted order (Cost, Balanced, direct premium, Quality), but cannot
    establish a full ranking. Balanced has `cost_complete=false` and
    `savings_claim_allowed=false`.

    Applying the later card to the 12 calls would add $0.0356982 (+2.69%),
    giving $1.3633722. This is a **what-if outside the approved plan**, not
    the run’s Balanced total. No sealed result was replaced.

    The summary’s `savings_pct` of 94.7% compares Cost with Quality among
    this run’s **complete** arms. It doesn’t include Balanced or update
    experiment 12’s figures: 95.2% for Cost versus direct premium and 95.8%
    for Cost versus Quality. See [the comparison definitions](../manual/glossary.md).

??? note "Run 03D-3: effective timeouts and verification"

    - The [timeout proposal](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/fix-c-timeout-proposal.md)
      changed the operator’s local settings: read 90 → 180 seconds, overall
      120 → 240. [#101](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/pull/101)
      passed the configured read timeout to the client. The overall value was
      recorded, **not enforced as an end-to-end deadline**. The repository
      defaults remain 90/120. Experiment 12’s settings matched the old client
      defaults, so its figures stand.
    - The change required new approval. Preregistration commit `454c8159`
      preceded the August 14, 2026 run `20260814T141510Z`;
      `plan_hash sha256:33821119…6b0b50` matched the manifest. Keyless Entra
      calls ran in task → repeat → arm order. `max_output_tokens=8192` was the
      only generation setting from the plan. Temperature stayed at the
      unrecorded service default.
    - **287/288 attempts graded (99.65%)**, up from 96.18%, one HTTP 408 and
      no HTTP 429s. No arm fell below 90% grading coverage and no budget or
      retry cutoff invalidated the run. The 4.17 percentage point pass-rate
      gap in experiment 12 closed, consistent with its timeouts. Different
      backends mean this wasn’t a controlled test of latency alone.
    - `measured=true`, `evidence_tier=directional`: one tenant, one region,
      one run. With the local sealed traces and rate snapshot,
      `cost-router measure replay --run <run-directory>` reproduced the
      summary byte for byte. The run retains `output_sha256` for verification;
      raw answers aren’t public.

The change in Balanced raised another question: [when we repeated a prompt,
did the backend and its recorded cache tokens stay the same?](../manual/prompt-cache-observed.md)
We read the existing traces after the run, without paying for new calls.
