# Running the same comparison three times {#why-we-ran-the-same-24-tasks-three-times}

We put together 24 coding tasks to compare Model Router's three modes with calling
`gpt-5.6-sol` directly. We ran the comparison three times and changed the settings after each of the
first two runs. We voided the first comparison, lost tasks to timeouts in the second and
got answers from a model with no rate in the third.

## Voiding the first comparison {#we-voided-the-first-comparison}

In [experiment 11](11-router-modes-void.md) the output limit was too low, so too few of the
Quality answers could be graded. Separately, 125 attempts had no usable rate for cached input.
Either problem would have been enough to void the comparison.

We kept the notes anyway, because they explain why the settings changed in the next run.

## Checking the timeouts in the second comparison {#the-second-comparison-had-11-timeouts}

For [experiment 12](12-router-modes-measured.md) we filled in the cached-input rate and raised
the output limit, which let us price all four routes. Each router mode passed 23 of the
24 tasks. The direct calls passed all 24.

We checked the logs to see which task each mode had missed. Cost and Balanced had
missed `toll-schedule`, and Quality had missed `dedupe-stable`. In each case all three attempts
had timed out, because the client waited no more than 90 seconds to read a response. All 11
requests cut off that way had gone through the router.

We had decided before the run that a task needed two passing attempts out of three, and an
answer that never arrives can't pass. That's a fair rule if you're waiting for a patch, but it
doesn't show which model writes better code. So the next thing we changed was the wait.

## Checking which models answered in the third comparison {#in-the-third-comparison-different-models-answered}

[Experiment 13](13-router-modes-rate-card-gap.md) raised the read timeout to 180 seconds. Only
one attempt timed out, and all four routes passed all 24 tasks. The settings also listed a
240-second overall limit, but the client only enforced the read timeout.

The models behind the Balanced route were different, though. Both runs sent those requests to
the `model-router` deployment.

| Route | Models named in the replies |
| --- | --- |
| Balanced in experiment 12 | 57 Grok replies, 9 from `gpt-5.4`, 3 from `gpt-5.5` |
| Balanced in experiment 13 | 60 from `gpt-5.6-sol`, 12 from `gpt-5.6-terra` |

The rate card for experiment 13 had no entry for `gpt-5.6-terra`. We couldn't price those
12 replies, so we didn't publish a saving for Balanced. The replies name the models but don't
say why Foundry chose them.

## Reading cost alongside other results {#what-we-look-at-alongside-the-cost}

After three runs, we read a cost together with which model answered, how many requests never
came back and whether every reply had a rate. Even when all of that checks out, the numbers
come from 24 tasks in one environment, and the next run may look different.

Before calling Azure, we had tried a smaller question on prepared examples: if a cheap
candidate fails, is another attempt worth it? In the [patch example](08-arena.md) the second
candidate passed but took longer. On [six hard tasks](04-no-free-lunch.md) it saved nothing.

## Building it with the Foundry API {#foundry-api}

Between the runs we changed the output limit, the read timeout and the rate card. All three are set in a
run plan, a YAML file that describes the whole comparison. Below is part of an example plan, with the output
limit and timeouts from experiment 13. The rate card is set earlier in the file, under `rate_card`.
Experiment 13 used the August 5 card. The example uses the August 15 card, which includes `gpt-5.6-terra`.

```yaml title="samples/foundry/four_routes.example.yaml"
--8<-- "samples/foundry/four_routes.example.yaml:limits"
```

This command reads local files and prints a summary of the plan. It doesn't contact Azure.

```bash
cost-router benchmark plan --config samples/foundry/four_routes.example.yaml
```

```text title="Part of the output"
    planned cells   : 288
    transport cutoffs : read 180s, overall 240s (NOT ENFORCED: no runner deadline)
                        differs from committed default: read 90s → 180s, overall 120s → 240s
    preregistration   : NONE PINNED — `benchmark run --live` will refuse
```

As the last line says, the example has no preregistration (the decision rules you commit before a run), so
it can't start a paid run.
[Review a run before spending](../manual/run-plan.md) explains what a real run needs and how it gets
approved. The complete plan is in
[`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml),
and [Foundry API sample code](../manual/foundry-samples.md#setup) has the script that creates the
deployments.

[See the four routes in experiment 12](../manual/routing-measured-results.md){ .md-button .md-button--primary }
[Browse all 13 notes](index.md){ .md-button }
