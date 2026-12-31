# How to read the results

A figure like "the router saved 95%" doesn't mean much until you know what it was compared with and
which tasks were run. This page explains where the numbers in our 13 model-routing experiments come from
and what each run can't tell you. The site is an independent project. It isn't official Foundry
documentation, and nothing here is a service guarantee. We calculated the costs ourselves and haven't
checked them against an Azure invoice.

## Where each number comes from

Model Router is the Azure AI Foundry service that picks a model for each request. In experiments 11–13
we sent the same 24 coding tasks through its Cost, Balanced and Quality modes and straight to
`gpt-5.6-sol`. Those are the four routes in the tables below.

| Experiments | What it tells you | What it doesn't |
| --- | --- | --- |
| [01–08, offline](manual/projection-results.md) | How a selection rule behaves with prepared check results and example token rates | What a real model would cost or how many tasks it would pass |
| [09, five requests](lab-notebook/09-live-routing-proof.md) | Which models answered and how many tokens they reported | Whether the answers were right, because we didn't grade them. The recorded cost also leaves out the markup Model Router charges on input tokens. |
| [10, saved calls](lab-notebook/10-measured-ledger.md) | Whether the costs in saved records of the same five prompts can be recalculated without calling Azure | Anything new about the models, or a corrected price |
| [11, void](lab-notebook/11-router-modes-void.md) | Why we couldn't use the first comparison of four routes | Which route was cheaper or gave better answers |
| [12, fully priced](manual/routing-measured-results.md) | Cost and pass rate on 24 tasks, with 11 timeouts | Whether another run would get the same models, savings or response times |
| [13, incomplete cost](lab-notebook/13-router-modes-rate-card-gap.md) | What changed on those tasks with a longer timeout | How much Balanced cost or saved in total |

A record labeled `measured=true` came from real calls. The label doesn't say whether the run met the
rules we had set for it, and experiment 11 has it even though we voided that run. The measured runs
covered at most 24 tasks in a single tenant, which is too few to generalize from, so we also label them
`evidence_tier=directional`. Replaying saved calls offline doesn't count as a new measurement.

The offline examples are labeled `measured=false`. Their model names, such as `mini-fast`, and the
rates in `samples/pricing/illustrative.yaml` are placeholders.

## What the savings are compared with

We quote three savings figures from the Foundry runs, and they don't all use the same baseline.

| Cost reduction | Experiment | Lower-cost route | Compared with |
| ---: | --- | --- | --- |
| 95.2% | 12 | `router-cost` | `direct-premium` |
| 95.8% | 12 | `router-cost` | `router-quality` |
| 94.7% | 13 | `router-cost` | `router-quality` |

Only the first row compares Cost mode with calling `gpt-5.6-sol` directly (`direct-premium`). The other
two compare the cheapest and most expensive routes in the same run, after leaving out any route with a
reply we couldn't price. Each figure is `1 − route cost / baseline cost`, calculated before the totals
are rounded. When you quote one, include the route's
[pass rate and grading coverage](manual/glossary.md) too.

## How costs are counted

- The offline examples don't call a model. The replay looks up prepared check results and counts only the
  cost of the answer it chose (`selected-execution-only`). The candidates it didn't keep are added up
  separately in the [comparison of every candidate](lab-notebook/05-ensemble-fanout.md).
- In experiments 11–13 we priced each reply with `composite-rate-card-v2`. For a routed request, the cost
  is the router's input markup plus the usage charges of the model that answered. The totals leave out
  attempts we couldn't price. The [ledger guide](manual/ledger.md) shows how to recheck the arithmetic.

When a rate is missing, the cost of that reply is saved as `null` rather than zero. In experiment 11
this happened to 43.4% of the attempts, which was enough to void the run. It would have been void anyway,
because we could grade only 79.2% of the Quality attempts and had registered a minimum grading coverage
of 90% for every route. Experiment 13 met its thresholds, but 12 Balanced replies came from
`gpt-5.6-terra`, which had no rate, and that left the route `cost-incomplete`. Adding that rate to a newer
rate card doesn't change the record of the run.

## Publishing your own result {#before-you-publish-your-own-result}

Say which facts come from the vendor's specifications (Tier 1) and which are your project's assumptions,
such as the candidate order or a threshold (Tier 2). Keep credentials, your tenant's rates and raw
responses on your machine, and share only an export with identifying details masked. The
[measurement protocol](manual/measurement-protocol.md) covers what to settle before you approve a paid run.
