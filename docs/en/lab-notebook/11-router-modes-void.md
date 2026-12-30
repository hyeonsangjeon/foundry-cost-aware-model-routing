# 11 Why weren’t 288 attempts enough?

For the first time we ran the same Python tests against three Model Router modes
and a direct premium model. **The comparison was VOID.** Quality returned no code
15 times. Separately, we couldn’t price a single reply from Cost mode. Either
problem alone ruled out the planned four-way comparison.

## What we asked each deployment to do

The first task, `span-gaps`, was to turn `[2, 5, 9]` into `[3, 4]` by computing
consecutive gaps and reject lists that aren’t strictly increasing. We sent this and
[23 other Python tasks](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)
three times to each deployment. Each comparison strategy, or **arm**, therefore
had 72 planned attempts, called **cells**.

| Arm | Requested deployment | Backends seen in replies | Grading coverage | Task pass rate |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` only | 69/72 (95.8%) | 23/24 (95.8%) |
| `router-balanced` | `model-router` | Grok, `gpt-5.4`, `gpt-5.5` | 68/72 (94.4%) | 23/24 (95.8%) |
| `router-quality` | `model-router-quality` | `gpt-5`, `gpt-5.5` | **57/72 (79.2%)** | 19/24 (79.2%) |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` | 67/72 (93.1%) | 22/24 (91.7%) |

The two **79.2%** figures happen to match. **Grading coverage** asks how many
attempts returned something we could test. **Pass rate** asks how many tasks
passed at least two of their three attempts. A missing answer can’t count as
a pass, but one missed attempt needn’t lose the task.

## First problem: the average hid Quality’s shortfall

We could grade **261 of 288 attempts (90.6%)**. The
[rule we set before the run](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d-router-modes.md)
required **90% for each arm**, not for the run as a whole. Quality fell short.

Of the 27 attempts we couldn’t grade, seven timed out. The other **20 returned a
response but no final code**. They used the entire 2,048-token output allowance
on reasoning. In Quality mode that happened nine times on `gpt-5` and six times
on `gpt-5.5`. It happened five times on direct calls to `gpt-5.6-sol`.

That’s different from seeing a zero in a token counter. Grok sometimes reported
as many as 5,400 reasoning tokens **and** returned code we could test. We checked
the response body, just as [experiment 09](09-live-routing-proof.md) suggested.

## Second problem: Grok was on the card, but one rate was blank

We had worried about the five Claude models absent from our price list.
None appeared. Instead, **all 69 Cost replies and 56 Balanced replies** named
`grok-4-1-fast-reasoning`. Every one reported some cached input.

The [rate card used that day](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/samples/pricing/foundry-ext-router.yaml)
already listed Grok at $0.20 per million input tokens and $0.50 per million
output tokens. But `cached: null` meant it had **no price for cached input**.
The calculator withheld those calls rather than silently treating them as free.

| Arm | Unpriced cells | Priced amount (rounded) |
| --- | ---: | ---: |
| `router-cost` | 69/72 (95.8%) | — (no priced replies) |
| `router-balanced` | 56/72 (77.8%) | $0.259 (partial) |
| `router-quality` | 0/72 | $1.791 |
| `direct-premium` | 0/72 | $1.417 |

Even with perfect grading, **125/288 cells (43.4%)** missing a price would
still block the comparison. The priced cells added up to **$3.467533** against
a $20.00 budget, excluding those 125. That’s not an invoice or a basis for savings.

## What we changed instead of the rules

We had predicted `Cost ≤ Balanced ≤ Quality ≤ direct premium` by cost, with
Quality closest to direct premium on pass rate. Quality actually cost more
than direct premium and passed fewer tasks. With 15 answers missing, that’s a
reason to revisit the setup, not to rank the models.

We kept the failed prediction and the 90% floor. For
[experiment 12](12-router-modes-measured.md) we checked how to price cached Grok
input and quadrupled the output allowance so there was room to return code.

??? note "Run 03D: approval, limits and offline checks"

    - **Source:** [original preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/benchmarks/original-coding/prereg-03d-router-modes.md),
      August 6, 2026 run `20260806T023822Z`, rate-card hash `54b21e48…c4c4b707`.
      The v2 card included the router input markup ($0.14 per million input
      tokens). The missing cached rate is a different issue from [experiment 10](10-measured-ledger.md).
    - **Execution:** operator approval, then approval of the hashed plan before
      paid calls using keyless Microsoft Entra ID. The deployment without a
      `routing` block used Balanced by default. Requests ran sequentially by
      task, then repeat, then arm, always in the same order. No seed went to
      the API. Temperature was the unrecorded service default; `max_output_tokens`
      was the only generation setting from the plan.
    - **Checks:** 288/288 cells accounted for (`partial=false`), seven HTTP 408s,
      no HTTP 429s. The deterministic grader ran tests, not another model.
      Savings required a 60% task pass rate and a drop of at most 10 percentage
      points versus direct premium. Missing prices mean `cost_usd=null`, not zero.
      Cost and Balanced were cost-incomplete; `savings_claim_allowed=false`.
    - **Scope:** `measured=true`, `evidence_tier=directional`. One tenant, one
      region, 24 tasks. The sealed traces, manifest and raw answers stay local;
      `output_sha256` identifies captured answers without publishing them.
      With the snapshot, `cost-router measure replay --run <run-directory>`
      reproduced the summary byte for byte (`cost_mismatches: []`). That checks
      the record, not the validity of the comparison. See the
      [measurement protocol](../manual/measurement-protocol.md).
