# The case of the missing 24th task

Three router modes, three identical scores: **23 out of 24**. Calling `gpt-5.6-sol`
directly got 24. I wanted to know which problem the cheaper models couldn't solve.
The first clue was that it wasn't the same problem.

## A wrong answer and a late answer look alike

Take `toll-schedule`, a coding task in our [second comparison](12-router-modes-measured.md).
In Cost mode, all three attempts timed out. Balanced did the same. In Quality mode
it was `dedupe-stable` that timed out three times. None of those attempts gave the
grader a piece of code to run.

We'd agreed on the rule before the run: a task needed two passes in three tries.
No reply meant no pass. That made sense for someone waiting for a working patch,
but it didn't tell us that one model wrote better code.

> The number I needed next wasn't the price of a token. It was how long we had waited.

## Why we kept the first run

We'd already thrown out one comparison. In [experiment 11](11-router-modes-void.md)
the output limit left too few answers to grade in Quality mode. Separately,
125 attempts had no usable price. Either problem voided the run. We kept the notes
so a reader could see why we tried again.

We added the missing cached-input rate and raised the output cap. Now we could price
all four routes. But a longer answer could run into another limit: the client stopped
waiting after 90 seconds of read time. Eleven requests timed out, all through the router.

## Same address, different models

For [the third run](13-router-modes-rate-card-gap.md) we doubled the read timeout to
180 seconds. We also recorded a 240-second overall limit, but the client did not
enforce it. This time **only one attempt timed out**
and all four routes passed all 24 tasks. Then the cost calculation stopped making sense.

| What we requested | What the responses reported |
| --- | --- |
| Balanced in 12 | 57 Grok replies, 9 from `gpt-5.4`, 3 from `gpt-5.5` |
| Balanced in 13 | 60 from `gpt-5.6-sol`, 12 from `gpt-5.6-terra` |

The requests still said `model-router`. Our price list had no row for `gpt-5.6-terra`.
So those 12 prices are missing, not zero. **We don't quote a Balanced saving for
that run.** The records show the change in models, not why Foundry made it.

## What I would check first now

Before trying Azure, we'd tested a smaller question: when a cheap answer fails a check,
is it worth trying another candidate? On a [simulated patch](08-arena.md), the second
candidate passed but the extra step took time. On [six hard examples](04-no-free-lunch.md)
we saved nothing. Those were fixed examples, not predictions of the Azure runs.

Now I look for three things next to a price: which model actually replied, which
requests never came back, and whether every reply had a rate. Even then, these are
small runs in one tenant, not a guarantee for the next request.

[Inspect the four routes in experiment 12](../manual/routing-measured-results.md){ .md-button .md-button--primary }
[Browse all 13 notes](index.md){ .md-button }
