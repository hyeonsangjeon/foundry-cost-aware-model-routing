# Comparing four approaches on one task

This page follows one sample task, a fix for `parse_duration("1h30m")`, through four approaches:
the cheapest model alone, the premium model alone, all candidates in parallel, and one candidate
after another until one passes. If the fix has to cost less than $0.05, only the last approach
passes within the budget. It tries `swift-coder` and then `balanced-pro`. The demo shows $0.0328 for
the selected model and an estimated wait of 33.6 seconds.

## Find the patch in the demo

1. [Open the offline demo](/foundry-cost-aware-model-routing/demo/?run=1) and choose **Try one task**.
   The five examples there are separate from the 100-task replay.
2. Choose **Repo patch** (`t-0003`), which is selected by default. The function returns `None` for the
   input above when it should return `5400` seconds. It also has to keep returning `45` for `"45s"`,
   reject `""` and `"10x"`, and pass the existing single-unit tests.
3. Follow the two attempts shown above the cards. In the saved checks, `swift-coder` fails
   compilation and tests. `balanced-pro` passes all four checks, so no other candidate is tried.

## Cost, checks and time for each approach { #comparison }

The model names are placeholders, and the check results and costs are offline projections
(`measured=false`). The times are rough estimates for illustration. We didn't time any calls.

| Approach | Models tried | Checks | Cost shown | Estimated time |
| --- | --- | --- | ---: | ---: |
| Cheapest only | `swift-coder` | Fail | $0.0067 | 15.5 s |
| Premium only | `premium-max` | Pass | $0.0820 | 26.9 s |
| All candidates in parallel | `swift-coder`, `balanced-pro`, `deep-reasoner`, `premium-max` | Pass | $0.1798 | 26.9 s |
| Try in order | `swift-coder` → `balanced-pro` | Pass | $0.0328 | 33.6 s |

Look at which approaches pass before comparing the costs. The cheapest model alone fails, and the
other three approaches pass. The cards don't count cost the same way, though. The parallel card adds
up all four models, while the in-order card counts only `balanced-pro`. With the failed `swift-coder`
attempt included, the in-order total is $0.0395.

Suppose you also need the answer within 30 seconds. No passing approach meets both limits. Trying
models in order adds the two waits together (15.5 + 18.1 seconds). Calling all four in parallel
takes as long as the slowest model, `premium-max`, so it finishes in 26.9 seconds, the same as
calling `premium-max` alone. Of those two, the single call costs less.

??? example "The numbers before rounding"
    ```bash
    cost-router compare --task t-0003 --json
    ```

    For each approach, the JSON includes `models`, `chosen_model`, `passed`, `cost_usd` and
    `latency_ms`. The parallel approach passes if any of its candidates passes, and its
    `chosen_model` is `null`. It ties with premium alone for the fastest pass. The demo highlights
    both, and the CLI marks only the first. Costs are in US dollars and times in milliseconds:

    ```text
    selected     0.032793
    both tries   0.006680 + 0.032793 = 0.039473
    parallel     0.006680 + 0.032793 + 0.058390 + 0.081981 = 0.179844
    sequential   15485.0 + 18071.4 = 33556.4 ms
    parallel     max(15485.0, 18071.4, 21628.6, 26859.7) = 26859.7 ms
    ```

    The problem text in `samples/prompts/curated-arena.sample.json` is for display only. The check
    results come from `samples/responses/routing-signals.sample.json`, so no patch is generated or
    tested here. To estimate the times, `src/router/arena.py` takes the sample's 1,138 output tokens
    and 1,929 reasoning tokens and assumes a speed for each model tier.
    [Experiment 08](../lab-notebook/08-arena.md) explains the formula.

    The static page reads all five examples from `compare.json`. On the local server,
    `GET /compare` returns `tasks`, `default` and `arenas`. `GET /compare?task=t-0001` returns the
    same set of tasks with a different default.

## Other results for the same task ID

- The fourth card always checks candidates in order. `cost-router route-once --task-id t-0003` uses
  the same saved checks but applies the [threshold for comparing all candidates](experiment-atlas.md#selection).
  This patch reaches `0.75`, so the command checks all four. Three of them tie, and `balanced-pro`
  is selected because it comes before the other two in the policy.
- The demo's 100-task replay also has a `t-0003`, but it uses generated checks instead of the ones
  saved for the five examples. There, `balanced-pro` fails the tests and `deep-reasoner` is the
  first model to pass.

For a task that the cheapest model can handle, choose **Generate** (`t-0001`) in the demo or run
`cost-router compare --task t-0001`. It asks for a `slugify` function, and `mini-fast` passes on the
first try. The first and fourth approaches then use the same model, so their cost and time are the
same.
