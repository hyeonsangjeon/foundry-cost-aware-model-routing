# 10 Verifying the saved calls

On July 20, 2026, the day of [experiment 09](09-live-routing-proof.md), we also sent the same five prompts
four different ways and saved every call. For experiment 10 we put that four-way run into a ledger, one
row per task, and checked it without calling Azure again. All five rows passed. The command that checks
them also warns against using the router's cost, because it leaves out the markup that Model Router
charges on input tokens.

## What one ledger row contains

Task `t-0001` asks for a function where `slugify("Hello, World!")` returns `hello-world`. The
[saved run](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)
sent that task four ways, and the file calls each one an arm. One arm called three models, so the row for
this task contains six calls.

| Arm | Deployment requested | What came back for `t-0001` | Calls |
| --- | --- | --- | ---: |
| `cheapest` | `gpt-5.4-nano` | `gpt-5.4-nano` | 1 |
| `premium` | `gpt-5.4` | `gpt-5.4` | 1 |
| `ensemble` | `gpt-5.4-nano`, `gpt-5.4-mini`, `gpt-5.4` | All three replied in parallel, and we kept `gpt-5.4`. | 3 |
| `router` | `model-router` | `grok-4-1-fast-reasoning` | 1 |

The `ensemble` arm always keeps the last model on its list, so `gpt-5.4` wasn't chosen by comparing the
answers. We recorded the usage of all three calls and used the slowest one for the elapsed time. With six
calls per task, the five tasks add up to 30 saved calls. None of the answers were graded.

## Run the check offline { #how-to-reproduce }

With the CLI installed, run this from the repository root. The
[five-row ledger](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/ledger/arena-measured.ledger.jsonl)
already contains the usage and the rates, so you don't need credentials, the original workload or a
separate rate card.

```bash
cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
```

```text
records: 5
replayed: 5
  → each recorded call cost re-derived from its usage × the pinned rate card
  → router arm cost is pricing incomplete — missing Router input markup
     Model Router-derived cost omits the router input-token markup component. Retained as historical output; not publishable and not usable for a savings claim.
status: PASS
```

`PASS` means that the rows link together and that recalculating each call from its saved usage and rates
gives the recorded cost. Take the `premium` call in the table above, which went straight to GPT-5.4. The
ledger records 62 input and 68 output tokens for it, at $1.25 and $10 per million.
`(62 × 1.25 + 68 × 10) / 1,000,000` comes to $0.000758 at six decimal places, which matches the ledger.

## Router markup missing from the rate card {#the-charge-missing-from-the-rate-card}

The [rate card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-5series.yaml)
we used for the four-way run has list prices for the models that answered, but no rate for the markup
that Model Router charges on input tokens. So the check can reproduce the recorded cost to the last digit
even though that charge was never included. We didn't save a markup rate for the day of the run, July 20,
2026, and we didn't use a rate from another date in its place.

We left the ledger unchanged and added a versioned [pricing annotation](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)
that keeps the router's cost out of cost and savings comparisons. If the annotation is missing or doesn't
match the original files, the CLI reports `FAIL` for this ledger, and our reports withhold the router's
cost.

??? note "What the five rows recorded for each arm"

    These costs are the recorded usage multiplied by list prices. They aren't an Azure invoice. The first
    three arms called their deployments directly, and direct calls have no router markup, so only the
    router's cost is incomplete.

    | Arm | Models used across five tasks | Mean elapsed time | Recorded cost |
    | --- | --- | ---: | ---: |
    | `cheapest` | `gpt-5.4-nano` × 5 | 9.08 s | $0.001191 |
    | `premium` | `gpt-5.4` × 5 | 4.11 s | $0.015368 |
    | `ensemble` | nano, mini and GPT-5.4 on each task | 8.33 s | $0.022046 |
    | `router` | `gpt-5.4` × 3, `grok-4-1-fast-reasoning` × 2 | 12.18 s | $0.020806 **incomplete** |

    The four-way run had an output limit of 3,000 tokens and was separate from the router-only run timed in
    experiment 09. On `t-0001`, for example, Grok used 1,623 reasoning tokens in the four-way run and 1,078
    in the router-only run. The rows say `measured=true` because their usage came from live calls.
    Experiment 10 only read them back. The rows cover five tasks on one tenant, so treat the numbers as
    directional (`evidence_tier=directional`).

??? note "The two checks and what each one catches"

    1. The first check is on the record itself. Each row stores a `record_hash` of its own contents and a
       `previous_hash` that links it to the row before. If you change the router's cost for `t-0004` from
       $0.014502 to $0.000001 and leave the original hash in place, the check fails on row 3.
    2. The second check recalculates the cost. Even when the hashes agree, a row fails if the cost of a
       call doesn't match its saved usage and `pricing_snapshot`. When the router's call is the one that
       doesn't match, the error names `arms.router.calls[0].cost_usd`.

    Both checks look for consistency within the ledger. They can't tell you whether an answer was right or
    what Azure billed. In the [ledger code](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/measured.py),
    `outcome` holds the task and all four arms, and each row also stores `schema_version=1`, `captured_at`,
    `pricing_version` and the snapshot's `pricing_hash`.

    | Task | Previous hash (prefix) | Record hash (prefix) |
    | --- | --- | --- |
    | `t-0001` | `null` | `2ebe46b76991` |
    | `t-0003` | `2ebe46b76991` | `9f70f421498e` |
    | `t-0004` | `9f70f421498e` | `a3d0d95451ff` |
    | `t-0005` | `a3d0d95451ff` | `89b6da64fa12` |
    | `t-0006` | `89b6da64fa12` | `8847b126d77e` |

    The [script that builds the sample](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/scripts/build_measured_ledger_sample.py)
    sets `captured_at` to `2026-07-20T16:33:39+00:00`, the time stored in the saved run, so rebuilding the
    ledger produces the same bytes. The script overwrites the sample, while the command above only reads it.
    Records from the offline simulations go into a [separate ledger](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/record.py)
    (`measured=false`).

## Building it with the Foundry API {#foundry-api}

This sample saves each call as a row in a file and checks the file the way we checked the ledger above, by
recalculating the hashes and the costs. A row of our ledger holds all six calls for a task and the rates
used to price them. The sample writes one call per row and leaves the rates out, so its check also reads
the [August 15 rate card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-ext-router-2026-08-15.yaml).
The sample's costs include two things that are missing from the ledger: the router's markup on input tokens
and [the tokens in Grok's answers](09-live-routing-proof.md#zero-output-tokens-and-a-missing-router-charge).

```python title="samples/foundry/record_calls.py"
--8<-- "samples/foundry/record_calls.py:verify"
```

```bash
# Free, on the stand-in server
python samples/foundry/record_calls.py

# Makes 3 calls to your Azure deployment and saves them (billed)
python samples/foundry/record_calls.py --live --out results/local/calls.jsonl
```

```text title="Output from the stand-in server"
Offline replies. Nothing is sent to Azure (measured=false).

Making 3 calls to model-router.
3 rows checked. Every hash, link and cost fits.
last hash: d3dd2ed2ef4a...

The same rows, with the cost in row 2 changed from 0.01737658 to 0.000001:
row 2: the contents don't match record_hash
row 2: cost_usd should be 0.01737658
```

At the end of this run the sample changed one cost in a copy of the file, and row 2 failed both the hash
check and the cost check. The replies came from a stand-in server on your own machine and have nothing to do
with the July 20 run we checked above. The server makes up the token counts, so the costs are only examples.
Each row includes the time it was saved, so you'll see a different last hash.

[Verify a routing record](../manual/ledger.md#foundry-api) shows the code that writes the rows and the
command that checks a saved file. The full sample is
[`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py),
and [Foundry API sample code](../manual/foundry-samples.md) covers the setup.

For [experiment 11](11-router-modes-void.md) we added a rate card that includes the router markup and a
grader that runs the returned code.
