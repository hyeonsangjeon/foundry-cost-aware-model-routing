# 08 Comparing cost and wait time {#08-the-cheapest-passing-approach-took-the-longest}

We took one patch task and compared the cost and the wait for four approaches. Of the three that passed,
the cheapest one tried `swift-coder` first and moved on to `balanced-pro` when that failed. It also had
the longest wait, because the second attempt can't start until the first one finishes.

This is another offline simulation with placeholder model names, saved check results and example rates,
and no real model was called (`measured=false`). We calculated the waits from token counts and didn't
time anything.

## Four approaches to one patch

Task `t-0003` asks for a change to `parse_duration`. The function should turn `1h30m` into 5,400
seconds, keep `45s` working and reject empty input or `10x`. The [problem statement](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/prompts/curated-arena.sample.json)
is there for you to read and doesn't affect the result. Each pass or fail comes from the same saved
check results as in [experiment 02](02-curated.md), so no code is generated or run.

| Approach | Models | Projected cost | Calculated wait | Check |
| --- | --- | ---: | ---: | --- |
| Cheapest only | `swift-coder` | $0.006680 | 15,485 ms | Fail |
| Premium only | `premium-max` | $0.081981 | 26,860 ms | Pass |
| All in parallel | All four candidates | $0.179844 | 26,860 ms | Pass |
| Try in order | `swift-coder` → `balanced-pro` | **$0.032793** | **33,556 ms** | Pass |

`swift-coder` failed compilation and tests, and `balanced-pro`, `deep-reasoner` and `premium-max` all
passed. Running all four in parallel costs the sum of the four and takes as long as the slowest one.
Trying them in order stops at `balanced-pro`, and the wait is the two attempts added together. This
approach always goes in order, unlike the default router, which compared all four candidates on this task
in experiment 02.

!!! note "What the in-order cost counts"
    The $0.032793 for trying in order is the cost of `balanced-pro` alone, because for this approach the
    CLI counts only the selected result. Premium alone costs 2.5 times that, and running all four costs
    5.5 times that. With the failed `swift-coder` attempt included, trying in order costs $0.039473. Its
    calculated wait is 1.25 times the wait for premium alone.

    The CLI marks the cheapest and the fastest of the approaches that passed. Premium alone and all four
    in parallel have the same wait, and premium gets the mark because it comes first in the table. The
    CLI doesn't rank the three passing results by quality.

## A task that passes on the first attempt {#when-the-first-attempt-passes}

Task `t-0001` asks for a `slugify` function. `mini-fast` passes it on the first attempt, so using only
the cheapest model and trying models in order come out the same, at $0.000487 and 3,080 ms. Premium,
which is `balanced-pro` on this task, costs $0.006480, and running all three candidates costs
$0.008296. Both have a calculated wait of 4,399 ms. All four approaches pass.

??? info "How the waits are calculated"
    The sample data has no timings, so the CLI estimates each wait from the output and reasoning token
    counts in the sample. In the formula, `i` is the candidate's position in price order, counting from
    zero:

    ```text
    ms = 150 + 90*i + 1000*(output + reasoning) / max(40, 200 - 28*i)
    ```

    On `t-0003`, trying two models in order takes 15,485 + 18,071.4 = 33,556.4 ms. Running all four in
    parallel takes as long as the slowest one, 26,859.7 ms. We haven't adjusted the token counts or the
    constants to match a real deployment.

## Reproduce offline

```bash
cost-router compare --task t-0003
cost-router compare --task t-0001
```

Add `--json` to see costs to six decimal places. This [four-way comparison](../manual/head-to-head.md)
looks at one task at a time, so it has no pass criteria for a whole workload. `tests/test_arena.py`
checks the cost rules, the calculated waits and which approaches come out cheapest and fastest. In the
[demo](/foundry-cost-aware-model-routing/demo/?run=1), choose **Try one task** to switch between the two
tasks.

For the [next experiment](09-live-routing-proof.md) we sent five prompts to a real deployment, recorded
which model answered each one and measured how long it took.
