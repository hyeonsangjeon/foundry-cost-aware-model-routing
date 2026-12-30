---
hide: [toc]
description: Filter 13 experiments by source. Find the models, method, outcome and limits for each run.
---

# All 13 experiments {#experiment-list}

Choose a question to open the lab note. For side-by-side numbers, see the
[Foundry comparison](../manual/routing-measured-results.md) or the
[offline results](../manual/projection-results.md).

<div class="lab-board" markdown>
<fieldset class="run-filters">
  <legend>Filter by evidence</legend>
  <input type="radio" id="all" name="evidence" checked><label for="all">All <b>13</b></label>
  <input type="radio" id="measured" name="evidence"><label for="measured">Foundry <b>5</b></label>
  <input type="radio" id="offline" name="evidence"><label for="offline">Offline <b>8</b></label>
</fieldset>

<div class="runs runs-measured" markdown>

- **13** [What changed with a longer timeout?](13-router-modes-rate-card-gap.md) *Incomplete cost*{.lab-alert} <small>Timeouts fell from 11 to 1. Balanced sent 12 calls to `gpt-5.6-terra` with no price on file.</small>
- **12** [Which route cost least on 24 tasks?](12-router-modes-measured.md) *Measured* <small>Cost routed 68 replies through Grok and passed 23 tasks. Direct GPT passed 24.</small>
- **11** [Why discard a paid comparison?](11-router-modes-void.md) *Void*{.lab-alert} <small>Quality missed the grading floor. Separately, 125 of 288 attempts had no price.</small>
- **10** [Can we verify the run without calling Azure?](10-measured-ledger.md) *Record check* <small>Replaying the five records from 09 verified their integrity, not the prices.</small>
- **09** [What answered behind one deployment?](09-live-routing-proof.md) *Usage only* <small>`gpt-5.4` answered three prompts and Grok answered two. No correctness grade.</small>

</div>
<div class="runs runs-offline" markdown>

- **08** [Which route made us wait?](08-arena.md) *Offline* <small>Retrying gave the cheapest passing patch but the longest simulated wait.</small>
- **07** [Pick once or check before choosing?](07-model-router.md) *Offline* <small>A single pick passed 52 of 100 synthetic tasks. Checking candidates before choosing passed all 100.</small>
- **06** [Can we try fewer candidates?](06-fanout-dial.md) *Offline* <small>Stopping at the first pass took 13 attempts instead of 20. All six choices stayed the same.</small>
- **05** [What if every candidate runs?](05-ensemble-fanout.md) *Offline* <small>The whole group cost 3.74 times as much as the selected answers alone.</small>
- **04** [When does routing save nothing?](04-no-free-lunch.md) *Offline* <small>On each of six hard tasks, only the most expensive candidate passed.</small>
- **03** [What if we drop the expensive option?](03-coverage-cliff.md) *Offline* <small>Without the last candidate, 33 of 100 tasks lost a passing answer.</small>
- **02** [Why did the router stop here?](02-curated.md) *Offline* <small>Five decisions show first passes, retries and a tie broken by candidate order.</small>
- **01** [Do we always need the top model?](01-hero.md) *Offline* <small>Starting cheap kept 100 of 100 passes at 25.5% lower selected cost.</small>

</div>
</div>

<span id="shared-methodology"></span>

## How to compare results {#method}

**Foundry records** (`measured=true`) describe one tenant. We observed five prompts in 09,
verified the same records in 10, then tested 24 tasks three times per route in each of 11–13.
The evidence is directional. A missing price is not zero and a void run cannot support a savings claim.

**Offline simulations** (`measured=false`) use placeholder model names and fixed signals.
Run `cost-router experiment list` to find the named configurations. Their `expect` checks
can reject too few passes, implausible savings or excessive extra calls.
[Read the thresholds](../manual/experiments.md) or [open the offline demo](/foundry-cost-aware-model-routing/demo/?run=1).

**Compare like with like.** An arm is one strategy. Its pass rate counts tasks, while
grading coverage counts attempts. Check the [metric definitions](../manual/glossary.md)
and [pricing rules](../honesty.md) before quoting a percentage.
