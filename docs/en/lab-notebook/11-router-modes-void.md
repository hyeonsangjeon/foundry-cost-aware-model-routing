# 11 Comparing four routes for the first time {#11-the-first-comparison-which-we-voided}

On August 6, 2026 we sent the same Python tasks through Model Router's Cost, Balanced and Quality
modes and straight to `gpt-5.6-sol`. It was our first run with all four routes on the same tests,
and we had to void the comparison. On Quality, 15 replies came back with no code in them, and on
Cost we couldn't price a single reply. Either problem would have been enough on its own.

## Tasks and results for each deployment {#what-we-sent-to-each-deployment}

The first task, `span-gaps`, asks for a function that returns the gaps between consecutive
numbers, so `[2, 5, 9]` becomes `[3, 4]`. The function also has to reject a list that isn't
strictly increasing. We sent this one and
[23 other Python tasks](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/tree/main/benchmarks/original-coding)
to each deployment three times, so each of the four routes had 72 attempts.

| Route | Requested deployment | Models that answered | Grading coverage | Task pass rate |
| --- | --- | --- | ---: | ---: |
| `router-cost` | `model-router-cost` | `grok-4-1-fast-reasoning` only | 69/72 (95.8%) | 23/24 (95.8%) |
| `router-balanced` | `model-router` | Grok, `gpt-5.4`, `gpt-5.5` | 68/72 (94.4%) | 23/24 (95.8%) |
| `router-quality` | `model-router-quality` | `gpt-5`, `gpt-5.5` | **57/72 (79.2%)** | 19/24 (79.2%) |
| `direct-premium` | `gpt-5.6-sol` | `gpt-5.6-sol` | 67/72 (93.1%) | 22/24 (91.7%) |

Grading coverage is the share of attempts that came back with something we could test. The pass
rate counts tasks, and a task passes when at least two of its three attempts pass. A missing answer
counts as a failed attempt, but the task can still pass on the other two. For Cost and Quality the
two percentages happen to be the same.

## Checking grading coverage on Quality {#too-few-quality-answers-could-be-graded}

The [rule we set before the run](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/benchmarks/original-coding/prereg-03d-router-modes.md)
was that every route needed at least 90% of its attempts graded. The run as a whole reached 90.6%
(261 of 288 attempts), but Quality had only 57 of 72 (79.2%), so the comparison was void.

Of the 27 attempts we couldn't grade, seven had timed out. The other 20 came back without any
code, because the model had spent the whole 2,048-token output limit on reasoning. That happened
15 times on Quality (nine with `gpt-5` and six with `gpt-5.5`) and five times on the direct calls
to `gpt-5.6-sol`.

To tell whether a reply had code, we looked at its text, because token counts can be misleading. In
[experiment 09](09-live-routing-proof.md), Grok replies logged zero output tokens and contained
code anyway. In experiment 11, some Grok replies logged as many as 5,400 reasoning tokens and had
code we could test.

## Missing rate for Grok's cached input {#groks-cached-input-had-no-rate}

Before the run we had worried about five Claude models that weren't on the rate card, but none of
them answered. All 69 Cost replies and 56 of the 68 Balanced replies came from
`grok-4-1-fast-reasoning`, and every one of those 125 reported some cached input.

The [rate card we used for experiment 11](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/samples/pricing/foundry-ext-router.yaml)
had Grok at $0.20 per million input tokens and $0.50 per million output tokens, but its rate for
cached input was blank (`cached: null`). Our calculator leaves the cost empty when it needs a rate
that isn't there, so none of the 125 replies could be priced.

| Route | Attempts we couldn't price | Calculated cost (rounded) |
| --- | ---: | ---: |
| `router-cost` | 69/72 (95.8%) | None (no reply could be priced) |
| `router-balanced` | 56/72 (77.8%) | $0.259 (12 replies only) |
| `router-quality` | 0/72 | $1.791 |
| `direct-premium` | 0/72 | $1.417 |

That's 125 of 288 attempts (43.4%) that we couldn't price, which would have voided the comparison
even if we had graded every answer. The costs we could calculate add up to $3.467533 against a
$20.00 budget. That total leaves out the 125 calls and isn't an Azure invoice, so we don't work out
a saving from it.

## Our predictions and the changes for experiment 12 {#what-we-changed-for-experiment-12}

Before experiment 11 we had predicted that costs would rise in the order
`Cost ≤ Balanced ≤ Quality ≤ direct premium` and that Quality would come closest to the direct
calls on pass rate. Quality ended up costing more than the direct calls and passing fewer tasks.
But 15 of its replies had no code, so instead of ranking the models on that result we went back
over the settings.

We left the wrong prediction on record and kept the 90% rule. For
[experiment 12](12-router-modes-measured.md) we filled in a rate for Grok's cached input and
quadrupled the output limit, so that a model could finish reasoning and have room left for the
code.

??? note "Approval, settings and checks for experiment 11 (run 03D)"

    - Run `20260806T023822Z` followed the [original preregistration](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/1f0a334104d50dc74116a20071dffb3fa4b3d66a/benchmarks/original-coding/prereg-03d-router-modes.md),
      which calls each route an arm and each attempt a cell. It used the v2 rate card with hash
      `54b21e48…c4c4b707`. That card includes the router's markup of $0.14 per million input tokens,
      which was missing in [experiment 10](10-measured-ledger.md). The blank rate for cached input is
      a separate problem.
    - The operator approved the run, then the hash of its plan, before any paid call. Calls used
      keyless Microsoft Entra ID and went one at a time in a fixed order: task, then repeat, then
      route. The `model-router` deployment had no `routing` block, so it ran in the default mode,
      Balanced. The only generation setting taken from the plan was `max_output_tokens`. The client
      doesn't send a seed, and temperature stayed at the service default, which wasn't recorded.
    - All 288 attempts are in the record (`partial=false`), with seven HTTP 408s and no HTTP 429s.
      The grader runs a fixed set of tests and doesn't use a model. To claim a saving, a route had to
      pass at least 60% of its tasks and stay within 10 percentage points of the direct calls' pass
      rate. A reply we can't price is saved with `cost_usd=null`. That left Cost and Balanced with
      incomplete costs, and the run is marked `savings_claim_allowed=false`.
    - This was one run of 24 tasks in one tenant and one region (`measured=true`,
      `evidence_tier=directional`). The saved traces, manifest and answers stay on the local machine,
      and `output_sha256` identifies an answer without publishing its text. With those files,
      `cost-router measure replay --run <run-directory>` reproduced the summary byte for byte
      (`cost_mismatches: []`). That shows the record is intact, but the comparison stays void. The
      [measurement protocol](../manual/measurement-protocol.md) describes the checks.

## Building it with the Foundry API {#foundry-api}

This sample sends one task twice, first with the 2,048-token output limit from experiment 11 and then
with the 8,192 tokens we used in experiment 12. For the GPT models that answered on Quality, the limit
covers reasoning as well as the answer. If the model reaches it while still reasoning, the reply comes
back without any code and its `finish_reason` is `length`. We didn't save that field in experiment 11,
so we found the replies without code by looking at their text.

```python title="samples/foundry/output_limit.py"
--8<-- "samples/foundry/output_limit.py:limit"
```

```bash
# Free, on the stand-in server
python samples/foundry/output_limit.py

# Calls your Quality deployment twice (billed)
python samples/foundry/output_limit.py --live
```

```text title="Output from the stand-in server"
limit 2048
  finish_reason: length
  reasoning:     2048 tokens
  code to grade: no
limit 8192
  finish_reason: stop
  reasoning:     640 tokens
  code to grade: yes

The answers and token counts come from the offline stand-in, not from Azure.
```

The stand-in server on your own machine is set up to send an empty answer whenever the limit is 2,048,
so this output isn't a result from experiment 11. In that run, 57 of the 72 Quality replies did have
code, so with `--live` you may get code both times. You can read the whole file,
[`output_limit.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/output_limit.py),
on GitHub, and [Foundry API sample code](../manual/foundry-samples.md) covers running it on your own
deployments.
