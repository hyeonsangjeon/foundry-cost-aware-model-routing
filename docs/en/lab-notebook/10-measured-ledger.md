# 10 How can an incomplete price pass verification?

We put [experiment 09’s four-way capture](09-live-routing-proof.md) into a ledger
and checked it **without calling Azure again**. All five rows passed. The same
command warned us not to use the router price.

## Six calls behind one row

Take `t-0001`: write `slugify("Hello, World!")` so it returns `hello-world`.
The [saved run](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/foundry-arena-measured.json)
tried four strategies on this task. Each strategy is one **arm** of the comparison.
One arm called three models, so this row contains six calls.

| Strategy | Deployment requested | What came back for `t-0001` | Calls |
| --- | --- | --- | ---: |
| `cheapest` | `gpt-5.4-nano` | `gpt-5.4-nano` | 1 |
| `premium` | `gpt-5.4` | `gpt-5.4` | 1 |
| `ensemble` | `gpt-5.4-nano`, `gpt-5.4-mini`, `gpt-5.4` | All three replied in parallel. We kept `gpt-5.4`. | 3 |
| `router` | `model-router` | `grok-4-1-fast-reasoning` | 1 |

We kept the last model in the ensemble by design, not because a grader preferred
its answer. We recorded usage for **all three** and used the slowest call for elapsed
time. Across the five tasks, that makes **30 call records**. None of the answers was graded.

## Try the check offline { #how-to-reproduce }

With the CLI installed, run this from the repository root. The
[five-row ledger](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/ledger/arena-measured.ledger.jsonl)
already contains the usage and rates. You don’t need credentials, the original
workload or a separate pricing file.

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

`PASS` means the rows still link together and the arithmetic works. For the
direct GPT-5.4 call above, for example, the ledger records 62 input and 68 output
tokens. At $1.25 and $10 per million respectively, that’s
`(62 × 1.25 + 68 × 10) / 1,000,000`, or **$0.000758** to six decimals.

## What the ledger couldn’t tell us

The [list-price card](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/pricing/foundry-5series.yaml)
used for the capture had backend rates but **no router input markup**. We could
reproduce the recorded amount exactly and still be missing a charge. No applicable
markup rate was saved for July 20, 2026, so we didn’t retrofit a later one.

Instead, a [versioned pricing annotation](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/annotations/legacy-router-pricing.annotation.json)
keeps the ledger intact and excludes the router amounts from cost and savings
claims. If that annotation is missing or inconsistent, the CLI reports `FAIL` for
this ledger and the reports withhold router prices.

??? note "What the five rows recorded, by strategy"

    These are the original list-price calculations, **not an invoice**. The
    three strategies that called deployments directly don’t incur router markup.
    The router amount is historical only and can’t be compared with them.

    | Strategy | Models used across five tasks | Mean elapsed time | Recorded amount |
    | --- | --- | ---: | ---: |
    | `cheapest` | `gpt-5.4-nano` × 5 | 9.08 s | $0.001191 |
    | `premium` | `gpt-5.4` × 5 | 4.11 s | $0.015368 |
    | `ensemble` | nano, mini and GPT-5.4 on each task | 8.33 s | $0.022046 |
    | `router` | `gpt-5.4` × 3, `grok-4-1-fast-reasoning` × 2 | 12.18 s | $0.020806 **incomplete** |

    This was the four-way run with a 3,000-token limit, not the router-only
    timing table in experiment 09. Grok recorded 1,623 reasoning tokens on
    `t-0001` here, versus 1,078 there. The original `measured=true` refers to the
    live usage, not to any new spend in this experiment. Five tasks on one tenant
    remain directional evidence (`evidence_tier=directional`).

??? note "Two checks and what each one catches"

    1. **Record integrity.** Each row has a `record_hash` over its canonical
       contents and a `previous_hash` linking it to the row before. Changing
       the recorded routing amount for `t-0004` from $0.014502 (incomplete)
       to $0.000001 while leaving the original seal in place fails on row 3.
    2. **Cost replay.** Even an internally consistent row fails if a call amount
       disagrees with the stored usage and `pricing_snapshot`. For a mismatched
       router call, the verifier identifies `arms.router.calls[0].cost_usd`.

    These are consistency checks, not proof that a provider’s bill or an answer
    was correct. The [ledger implementation](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/measured.py)
    stores the task and all four arms in `outcome`, plus `schema_version=1`,
    `captured_at`, `pricing_version` and the snapshot’s `pricing_hash`.

    | Task | Previous hash (prefix) | Record hash (prefix) |
    | --- | --- | --- |
    | `t-0001` | `null` | `2ebe46b76991` |
    | `t-0003` | `2ebe46b76991` | `9f70f421498e` |
    | `t-0004` | `9f70f421498e` | `a3d0d95451ff` |
    | `t-0005` | `a3d0d95451ff` | `89b6da64fa12` |
    | `t-0006` | `89b6da64fa12` | `8847b126d77e` |

    [The sample builder](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/scripts/build_measured_ledger_sample.py)
    fixes `captured_at` at `2026-07-20T16:33:39+00:00`, so rebuilding from the
    capture produces identical bytes. It rewrites the sample; the command above
    only reads it. The [offline projection ledger](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/src/router/ledger/record.py)
    stays separate (`measured=false`).

For [experiment 11](11-router-modes-void.md) we needed more than repeatable arithmetic.
We added a rate card with both charges and a grader that could run the returned code.
