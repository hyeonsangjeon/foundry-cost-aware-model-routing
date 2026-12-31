# How routing works

A model can be picked at two different points. Foundry's Model Router picks one model for each
request, before any answer exists. The offline example in this repository decides after checking an
answer. If any check fails, it tries the next model on a list of candidates. Our Foundry
measurements are about the first kind of choice, and the offline example is about the second.

## An offline example with one test-writing task

The task is to write tests for `merge_intervals`, including cases for empty input and for ranges
that touch. The offline router has a policy that lists candidate models for each type of task. The
list for `test` has three, in order of assumed cost per solved task, lowest first. The model names
are placeholders we made up, and we wrote the check results for this task (`t-0006`) by hand. No
model was called (`measured=false`).

<div class="lab-trace" markdown>

**Candidates tried in order** <small>t-0006</small>

1. `mini-fast` *Tests failed*
2. `swift-coder` *Tests failed*
3. `balanced-pro` **Accepted**

</div>

An answer is accepted only if it passes every check. `mini-fast` and `swift-coder` both pass the
apply, compile and lint checks but fail the tests. `balanced-pro` passes all four, so the offline
router stops there. If no candidate passes, the router's record of the task, called a trace, names
the best attempt and sets `accepted` to false.

### The same task with three approaches

| Approach | Candidates checked | Result for `t-0006` |
| --- | --- | --- |
| Pick once | One, chosen from the task value explained below. Here it is the middle candidate, `swift-coder`. | It fails, and nothing else is tried. |
| Try in order | `mini-fast` first, then the next candidate after each failure. | `balanced-pro` passes on the third try. |
| Compare all | All three, scored by the fraction of checks they pass. The earlier candidate wins a tie. | `balanced-pro` wins. The cost of comparing includes all three. |

The task value decides which of the last two approaches the offline router uses. It is a score from
0 to 1 based on the task's difficulty, size and type. This task scores 0.55, below the default
threshold of 0.75 for comparing all candidates, so the router tries them in order. `t-0003`, a
repository patch, reaches 0.75, so all of its candidates are compared. Picking once is a rule we
wrote for a separate [offline comparison](../lab-notebook/07-model-router.md). It doesn't describe
Azure's algorithm.

```bash
cost-router replay --json         # find t-0006 and look at budget, attempts, signals, chosen
cost-router compare --task t-0006 # also shows the cheapest model alone and the premium model alone
```

The replay reports $0.0069 for this task. It looks up saved checks instead of calling models, and it
counts only the selected answer. All three candidates together come to $0.0089. If you made these
calls for real, the two failed attempts would take time and could cost money too, so $0.0069 would be
too low a budget. [Candidates and settings by task type](experiment-atlas.md) lists the candidates
for each type of task and shows where the threshold is set.
[Comparing four approaches on one task](head-to-head.md) works through a different task.

## How the model was picked on Foundry

`mini-fast`, `balanced-pro` and the other offline names don't stand for any Grok or GPT model. In
[experiment 12](routing-measured-results.md) we chose a deployment for each request, and the reply
told us which model had answered. We didn't run the three-step example above in that experiment.

| Deployment we requested | Who picked the model | Models that answered |
| --- | --- | --- |
| `gpt-5.6-sol` | We did. | `gpt-5.6-sol` answered every request. |
| `model-router` | Foundry, in Balanced mode. | Grok, `gpt-5.4` and `gpt-5.5` each answered some of the requests. |

Model Router also has a Cost mode and a Quality mode, and we used a separate router deployment for
each. In every mode the replies named the model Foundry had picked but didn't explain the choice. We
sent every task to each deployment three times to see how consistent the results were. All three went
out whether or not the first one passed, so they weren't retries.

## Building it with the Foundry API {#foundry-api}

With Model Router, your code names a single deployment. You send it one request, and `reply.model` tells
you which model answered.

```python title="samples/foundry/first_call.py"
--8<-- "samples/foundry/first_call.py:call"
```

To pick the model yourself, you list the deployments you want to try, cheapest first, and grade each
answer. The second sample runs the code in each reply against the task's tests. It stops when they pass
and calls the next deployment when they fail. The offline example above runs no tests, because we wrote
its check results by hand.

```python title="samples/foundry/try_in_order.py"
--8<-- "samples/foundry/try_in_order.py:loop"
```

```bash
# Free, on the stand-in server
python samples/foundry/first_call.py --task braid-channels
python samples/foundry/try_in_order.py --task braid-channels

# Calls your Azure deployments (billed)
python samples/foundry/first_call.py --task braid-channels --live
python samples/foundry/try_in_order.py --task braid-channels --live
```

```text title="first_call.py"
requested: model-router
answered:  gpt-5.5-2026-04-24
```

```text title="try_in_order.py"
gpt-5.4-nano   failed  $0.000082
gpt-5.4-mini   passed  $0.000410

all attempts   $0.000493
```

A small stand-in server on your own machine decides which model answers and makes up the token counts, so
the model names and costs above are examples.
[`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py)
and [`try_in_order.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/try_in_order.py)
are on GitHub, and [Foundry API sample code](foundry-samples.md) shows how to install and run them.

## Where to start

- To see how the rules work without sending any data, [replay the sample](install.md). The offline
  output calls the pass rate `coverage`.
- To try a local model first, use the [OpenAI-compatible proxy](openai-proxy.md). It can move on to
  the next model when a request fails or the reply is empty or badly formatted. It doesn't run your
  unit tests.
- To measure your own deployment, [review the run plan and spending cap](run-plan.md) and then
  [verify the saved record](ledger.md). A reply can be graded and still fail, so the results show
  both a pass rate and a grading coverage. The [glossary](glossary.md) explains the difference.

The project reads the number of cached tokens from each reply. It doesn't set a cache key or tie
requests to one model. [Checking prompt caching in the saved logs](prompt-cache-observed.md) describes
what we found in those records.
