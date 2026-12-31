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

Grok wrote every Cost reply in experiments 12 and 13, and
[the tokens in its answers are missing from our records](lab-notebook/09-live-routing-proof.md#zero-output-tokens-and-a-missing-router-charge).
The real savings are therefore slightly smaller than the table shows. For experiment 12 we estimate 94.8%
instead of 95.2%.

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

## Building it with the Foundry API {#foundry-api}

This code works out what one reply cost, by the same method as in experiments 11–13. It takes the token
counts from the reply and looks up the rates for the model that answered. If the rate card is missing one
of those rates, `cost_of` returns `None`.

```python title="samples/foundry/calculate_cost.py"
--8<-- "samples/foundry/calculate_cost.py:price"
```

```bash
# Free, on the stand-in server
python samples/foundry/calculate_cost.py
python samples/foundry/calculate_cost.py --direct gpt-5.6-terra \
  --card samples/pricing/foundry-ext-router.yaml

# Calls your Azure deployment (billed)
python samples/foundry/calculate_cost.py --live
```

```text title="Output from the stand-in server"
answered: grok-4-1-fast-reasoning
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
router:   $0.000023
model:    $0.000379
total:    $0.000402

answered: gpt-5.6-terra
tokens:   {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
cost:     unknown, because the card is missing a rate for gpt-5.6-terra
```

`router` is the markup that Model Router charges on input tokens, and `model` is the charge for the model
that answered. The second command calls `gpt-5.6-terra` directly and uses the August 5 rate card from
experiment 13. That card has no entry for the model, so the cost is unknown. A small stand-in server on
your own machine sends both replies and makes up the token counts, so the total isn't a measured cost or
one of our offline results.

You can read all of [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py)
on GitHub. [Foundry API sample code](manual/foundry-samples.md) explains how to install the samples and run
them against your own deployments.

## Publishing your own result {#before-you-publish-your-own-result}

Say which facts come from the vendor's specifications (Tier 1) and which are your project's assumptions,
such as the candidate order or a threshold (Tier 2). Keep credentials, your tenant's rates and raw
responses on your machine, and share only an export with identifying details masked. The
[measurement protocol](manual/measurement-protocol.md) covers what to settle before you approve a paid run.
