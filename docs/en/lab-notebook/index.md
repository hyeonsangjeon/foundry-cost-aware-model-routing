---
hide: [toc]
description: All 13 routing experiments, five on Azure AI Foundry and eight offline, with a line or two on what we ran and what came out.
---

# All 13 experiments {#experiment-list}

These experiments are about choosing a model for each coding task. Eight are offline simulations, and
five are based on real calls to Azure AI Foundry, whose Model Router picks a model for each request. In
11, 12 and 13 we compared four routes: the router's Cost, Balanced and Quality modes, and direct calls to
`gpt-5.6-sol`.

Click a title to read the lab note, or a file name to open sample code that does the same job with the
Foundry API. [Foundry API sample code](../manual/foundry-samples.md) explains how to install and run it.

If you'd rather compare numbers, there's a table for the
[four Foundry routes in experiment 12](../manual/routing-measured-results.md) and another for the
[offline experiments](../manual/projection-results.md).

<div class="lab-board" markdown>
<fieldset class="run-filters">
  <legend>Filter by evidence</legend>
  <input type="radio" id="all" name="evidence" checked><label for="all">All <b>13</b></label>
  <input type="radio" id="measured" name="evidence"><label for="measured">Foundry <b>5</b></label>
  <input type="radio" id="offline" name="evidence"><label for="offline">Offline <b>8</b></label>
</fieldset>

<div class="runs runs-measured" markdown>

- **13** [Running the comparison again with a longer timeout](13-router-modes-rate-card-gap.md) *Incomplete cost*{.lab-alert} <small>We repeated experiment 12 and waited up to twice as long for each reply. Timeouts fell from 11 to 1, but twelve Balanced replies came from `gpt-5.6-terra`, which wasn't in our rate card, so we couldn't price them. [`timeout_and_retry.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/timeout_and_retry.py){.run-code}</small>
- **12** [Comparing cost and pass rate on four routes](12-router-modes-measured.md) *Measured* <small>All four routes got the same 24 coding tasks, three times each. The Cost route was the cheapest, and all 68 of its replies came from Grok. It passed 23 tasks, and direct calls to GPT passed all 24. [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py){.run-code}</small>
- **11** [Comparing four routes for the first time](11-router-modes-void.md) *Void*{.lab-alert} <small>On our first try at comparing the four routes, too few Quality answers could be graded and 125 of the 288 attempts had no usable rate. Either problem was enough to void the run. [`output_limit.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/output_limit.py){.run-code}</small>
- **10** [Verifying the saved calls](10-measured-ledger.md) *Record check* <small>We replayed five saved records without calling Azure. They came from sending the prompts in 09 four different ways, and all of them were intact. The replay doesn't check whether the prices are right. [`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py){.run-code}</small>
- **09** [Sending five requests to Model Router](09-live-routing-proof.md) *Usage only* <small>Five prompts went to one Model Router deployment. `gpt-5.4` answered three, Grok answered two, and we didn't grade the answers. [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py){.run-code}</small>

</div>
<div class="runs runs-offline" markdown>

- **08** [Comparing cost and wait time](08-arena.md) *Offline* <small>We compared four approaches on one patch task. Of the ones that passed, trying candidates in price order was the cheapest and had the longest calculated wait. [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py){.run-code}</small>
- **07** [Picking once versus checking first](07-model-router.md) *Offline* <small>Picking one model up front passed 52 of 100 synthetic tasks, and checking the candidates before choosing passed all 100. [`pick_once.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/pick_once.py){.run-code}</small>
- **06** [Stopping at the first pass](06-fanout-dial.md) *Offline* <small>We ran the six tasks from 05 again and stopped at the first candidate that passed. That took 13 attempts instead of 20, and none of the six choices changed. [`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py){.run-code}</small>
- **05** [Calling every candidate](05-ensemble-fanout.md) *Offline* <small>Comparing every candidate on six tasks cost 3.74 times as much as the six answers we kept. [`call_in_parallel.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/call_in_parallel.py){.run-code}</small>
- **04** [Routing six hard tasks](04-no-free-lunch.md) *Offline* <small>We set up six hard tasks that only the most expensive candidate could pass. Comparing every candidate led to that one each time, so the selected models cost the same as always using it. [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py){.run-code}</small>
- **03** [Dropping the two most expensive models](03-coverage-cliff.md) *Offline* <small>We took two expensive models out of the candidate lists and ran the 100 tasks from 01 again. The cost went down, but 33 tasks no longer had a candidate that passed. [`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py){.run-code}</small>
- **02** [Following five routing decisions](02-curated.md) *Offline* <small>This one follows five tasks from the first check to the final choice. Two passed on the first try, two needed retries and one was a tie settled by candidate order. [`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py){.run-code}</small>
- **01** [Trying the cheapest model first](01-hero.md) *Offline* <small>On each of 100 tasks we kept the cheapest answer that passed every check. All 100 passed, and the selected models cost 25.5% less than always using the most expensive candidate. [`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py){.run-code}</small>

</div>
</div>

<span id="shared-methodology"></span>

## How to compare results {#method}

Experiments 09–13 use records from real Azure calls (`measured=true`), all in one tenant. We sent five
prompts in 09 and checked saved calls for the same prompts in 10. In 11, 12 and 13 we sent 24 tasks through
each route three times. Those are small samples, so the results can only suggest a direction. If a reply
has no rate, its cost is unknown and we don't quote a saving for that route. We don't quote one for the
void run either.

Experiments 01–08 are offline simulations (`measured=false`) with sample model names and prepared check
results. `cost-router experiment list` prints the ones you can run by name. Each of those has an `expect`
block that can fail the run, for example when too few tasks pass, the saving is outside the expected
range or there are too many extra calls. The experiment guide explains the
[thresholds](../manual/experiments.md), and you can try a run in the
[offline demo](/foundry-cost-aware-model-routing/demo/?run=1).

Pass rate counts tasks and grading coverage counts attempts, so the two can differ for the same route.
The [glossary](../manual/glossary.md) defines both, along with "arm", which is what the run plans call a
route. [How to read the results](../honesty.md) explains how we calculate costs and what each saving is
compared with.
