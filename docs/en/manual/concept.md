# When does the router pick a model?

There are two different decisions. **Before an answer**, a router can pick a model
for the prompt. **After an answer**, your application can check it and decide whether
to try again. The Foundry measurements and the offline examples test different decisions.

## Follow one test-writing task

Suppose we need tests for `merge_intervals`, including empty input and ranges that touch.
Our `test` policy orders three candidates by estimated cost per solved task. Below are
the actual **sample signals** for `t-0006`, not real model evaluations (`measured=false`).

<div class="lab-trace" markdown>

**Check each result in order** <small>t-0006</small>

1. `mini-fast` *Tests failed*
2. `swift-coder` *Tests failed*
3. `balanced-pro` **Accepted**

</div>

A candidate must pass every supplied check. Both early candidates passed the apply,
compile and lint checks but failed the test check. The third passed all four.
The router stopped there. If none pass, `accepted` is false even if the trace names a best attempt.

### Change only the selection rule

| Rule | Which candidates are checked? | Result on the same sample |
| --- | --- | --- |
| Pick once | The difficulty estimate points to the middle candidate, `swift-coder`. | Fails. No second chance. |
| Try in order | Start with `mini-fast` and advance only on failure. | `balanced-pro` passes on step three. |
| Compare everyone | Score all three by the fraction of checks passed. Prefer the earlier candidate in a tie. | `balanced-pro` wins. All three count toward the group cost. |

The default replay uses the second rule here. A task value of 0.55 is below the
0.75 threshold for comparing multiple candidates. A repository patch like `t-0003`
reaches that threshold and takes the third path. The one-pick rule is a separate
[offline comparison](../lab-notebook/07-model-router.md), not a description of Azure's algorithm.

```bash
cost-router replay --json         # find t-0006: budget, attempts, signals, chosen
cost-router compare --task t-0006 # compare against fixed cheap and premium choices
```

The replay counts **only the selected answer** ($0.0069) because it looks up saved
checks. The all-candidate comparison totals $0.0089. Don't use the first figure
to budget three real calls: earlier attempts can cost money and time.
[Inspect the policy by task](experiment-atlas.md) or [try a different problem](head-to-head.md).

## What actually ran on Foundry?

`mini-fast` and `balanced-pro` are placeholders. They have **no fixed mapping** to
Grok or GPT. In [experiment 12](routing-measured-results.md), we chose a deployment
and read the model name from each response. We did not run the three-step sample above.

| Request | Who picks the answering model? | What we observed |
| --- | --- | --- |
| `gpt-5.6-sol` | We did, directly. | The requested model served every response. |
| `model-router` | Foundry, in Balanced mode. | Grok, `gpt-5.4` and `gpt-5.5` served different requests. |

Cost and Quality use two other router deployments. We can see the selected model,
not Foundry's private selection rules. **Three repeats** per task measured consistency;
they were not retries triggered by failures.

## Which path should I use?

- **Learn the rules without sending data:** [replay the sample](install.md). The pass rate is `coverage` in the offline output.
- **Try a local model first:** the [OpenAI-compatible proxy](openai-proxy.md) can retry on transport, empty-output or format failures. It doesn't run your unit tests.
- **Measure a deployment:** [review the run plan and spending cap](run-plan.md), then [verify the saved record](ledger.md). A response can be gradable without passing. [See both denominators](glossary.md).

The project reads cached-token usage from responses. It does not set a cache key or
pin a backend. See [what the cache records tell us](prompt-cache-observed.md).
