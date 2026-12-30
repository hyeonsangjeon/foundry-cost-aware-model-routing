# 08 Why was the cheapest passing route the slowest?

We compared four ways to handle one patch and added an **illustrative wait time**.
Trying `swift-coder` before `balanced-pro` gave the lowest selected cost among the passing routes.
It also took the longest in the simulation because the second attempt had to wait for the first.

The models are synthetic aliases. We used offline checks and example prices, with no live calls (`measured=false`). The times are calculated, not measured.

## One patch, four paths

Task `t-0003` asks for a change to `parse_duration`: convert `1h30m` to 5,400 seconds, keep `45s` working
and reject empty input or `10x`. The [problem statement](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/prompts/curated-arena.sample.json)
is for display. The pass or fail comes from the same fixed checks as [02](02-curated.md), not from running generated code.

| Strategy | Models | Projected cost | Illustrative wait | Check |
| --- | --- | ---: | ---: | --- |
| Cheapest only | `swift-coder` | $0.006680 | 15,485 ms | Fail |
| Premium only | `premium-max` | $0.081981 | 26,860 ms | Pass |
| All in parallel | All four candidates | $0.179844 | 26,860 ms | Pass |
| Retry in order | `swift-coder` → `balanced-pro` | **$0.032793** | **33,556 ms** | Pass |

`swift-coder` failed compilation and tests. `balanced-pro`, `deep-reasoner` and `premium-max` all passed.
The parallel strategy counts all four costs and waits for the slowest. The retry strategy stops at `balanced-pro`
and adds both waits. Unlike the default router in 02, this row always tries candidates in order.

!!! note "Two waits, one selected cost"
    The CLI prices only the selected `balanced-pro` result. Premium alone costs **2.5 times** as much
    and all four cost **5.5 times** as much. Including the failed first attempt would put the retry route
    at **$0.039473**. Its projected wait is **1.25 times** the premium wait.

    Only passing paths compete for lowest cost and shortest wait here. Premium and parallel tie on time; the CLI marks premium because it comes first. All three passes count equally.

## What if the first attempt passes?

For `t-0001`, writing `slugify`, `mini-fast` passes immediately. Cheapest-only and ordered routing tie at
**$0.000487 and 3,080 ms**. Premium (`balanced-pro`) costs $0.006480 and all three candidates together cost $0.008296.
Both take an illustrative 4,399 ms. All four paths pass.

??? info "Where the milliseconds come from"
    The sample has no timing data. The calculation uses the candidate's zero-based position `i` in price order and the synthetic output and reasoning token counts:

    ```text
    ms = 150 + 90*i + 1000*(output + reasoning) / max(40, 200 - 28*i)
    ```

    On `t-0003` the sequential wait is 15,485 + 18,071.4 = 33,556.4 ms. The parallel wait is the maximum, 26,859.7 ms. Neither the token estimates nor the constants are calibrated to a deployment.

## Reproduce offline

```bash
cost-router compare --task t-0003
cost-router compare --task t-0001
```

Add `--json` to see costs to six decimal places. This [four-way comparison](../manual/head-to-head.md) has no workload threshold.
`tests/test_arena.py` checks the cost rules, projected waits and winners.
In the [demo](/foundry-cost-aware-model-routing/demo/?run=1), choose **Try one task** to switch between the two tasks.

[Next: see which models actually served the five prompts and where the measured times came from.](09-live-routing-proof.md)
