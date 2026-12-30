# What can we claim from a run?

“The router saved 95%” leaves out the two most important facts: **compared to what,
and on which tasks?** This is an independent project, not an official Foundry guide,
an Azure bill or a service guarantee.

## Check the source

| Evidence | What it supports | What it cannot tell us |
| --- | --- | --- |
| [01–08, offline](manual/projection-results.md) | What a rule does with fixed synthetic checks and illustrative rates. | What a real model will cost or solve. |
| [09, five prompts](lab-notebook/09-live-routing-proof.md) | Which backends responded and what usage they returned. | Correctness was ungraded. The router markup is missing. |
| [10, the same records](lab-notebook/10-measured-ledger.md) | Whether we can reconstruct the record from 09. | No new observation or corrected price. |
| [11, void](lab-notebook/11-router-modes-void.md) | Why the first four-route comparison failed. | No cost or quality ranking. |
| [12, complete](manual/routing-measured-results.md) | A priced comparison on 24 tasks with 11 timeouts. | No guarantee of the same model mix, savings or response time tomorrow. |
| [13, partial prices](lab-notebook/13-router-modes-rate-card-gap.md) | What changed on those tasks after a longer timeout. | No savings claim for Balanced. |

`measured=true` means the underlying record came from real calls. It does not mean
the run passed its checks. The measured runs are small and in a single tenant:
`evidence_tier=directional`. Replaying a capture offline is not a new measurement.
The offline examples are `measured=false`; names like `mini-fast` and rates in
`samples/pricing/illustrative.yaml` are placeholders.

## Name the baseline

| Cost reduction | Run | Lower-cost route | Compared with |
| ---: | --- | --- | --- |
| **95.2%** | 12 | `router-cost` | `direct-premium` |
| **95.8%** | 12 | `router-cost` | `router-quality` |
| **94.7%** | 13 | `router-cost` | `router-quality` |

Only the first row asks “what if I'd called `gpt-5.6-sol` directly?” The other two
compare the cheapest and most expensive fully priced strategies in their own run.
Each uses the **unrounded** totals: `1 − route cost / baseline cost`. Always include
the [pass rate and grading coverage](manual/glossary.md) as well.

## Missing is not free

In 11, Quality's grading coverage was **79.2%**, below the registered 90% floor.
Separately, **43.4%** of attempts had no price. Either issue alone voided the run.
In 13, the run cleared its gates, but 12 Balanced calls to `gpt-5.6-terra` lacked
a rate. The amount for each is `null`, not zero, and that strategy is `cost-incomplete`.
Fixing the rate card later does not rewrite the original record.

- **Offline:** looking up a check does not call a model. The replay records the chosen
  answer (`selected-execution-only`); the [all-candidate comparison](lab-notebook/05-ensemble-fanout.md) accounts for the other candidates separately.
- **Foundry:** experiments 11–13 use `composite-rate-card-v2`. Router cost includes
  an input markup and the chosen backend's usage charges. The reported sum includes
  only priced attempts. [Verify a ledger](manual/ledger.md) to check the arithmetic, not the invoice.

## Before publishing your own result

Separate vendor specifications (Tier 1) from project assumptions such as the
candidate order or threshold (Tier 2). Keep credentials, tenant rates and raw responses
local. Share only the masked export. [Review the measurement protocol](manual/measurement-protocol.md)
before approving a paid run.
