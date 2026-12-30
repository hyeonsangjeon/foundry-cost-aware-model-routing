# One task, four routes

Can you fix `parse_duration("1h30m")` for less than **$0.05**? In this
simulation, only one passing route fits: try `swift-coder`, then `balanced-pro`.
The demo shows **$0.0328** for the selected model and **33.6 seconds** of
illustrative waiting time.

## Find the patch in the demo

1. [Open the offline demo](/foundry-cost-aware-model-routing/demo/?run=1)
   and click **Try one task**. These five examples are separate from the
   100-task simulation.
2. Choose **Repo patch** (`t-0003`, the default). The function should return
   `5400` seconds instead of `None`, keep `"45s"` → `45`, reject `""` and
   `"10x"`, and still pass the single-unit tests.
3. Follow the two attempts above the cards. The saved checks show that
   `swift-coder` fails compilation and tests. `balanced-pro` passes all four
   checks, so the ordered route stops.

## Which route fits the budget? { #comparison }

All names are placeholders. The checks and costs are offline projections
(`measured=false`); the times are illustrations, not stopwatch readings.

| Route | Models tried | Checks | Cost shown | Time |
| --- | --- | --- | ---: | ---: |
| Cheapest only | `swift-coder` | Fail | $0.0067 | 15.5 s |
| Premium only | `premium-max` | Pass | $0.0820 | 26.9 s |
| All candidates in parallel | `swift-coder`, `balanced-pro`, `deep-reasoner`, `premium-max` | Pass | $0.1798 | 26.9 s |
| Retry in order | `swift-coder` → **`balanced-pro`** | Pass | **$0.0328** | 33.6 s |

**Filter by pass first.** The cheapest model fails. The three other models
pass, but the parallel card counts all four costs, not just one passing model.
The ordered card counts only `balanced-pro`. Even counting the failed
`swift-coder` attempt, the two together would cost **$0.0395**.

**Now try a 30-second limit.** No passing route meets both limits. Sequential
routing adds both waits (15.5 + 18.1 seconds). The parallel route waits only
for the slowest model, `premium-max`, so it ties premium alone at 26.9 seconds.
Of those two, premium alone costs less.

??? example "Check the numbers before display rounding"
    ```bash
    cost-router compare --task t-0003 --json
    ```

    The JSON includes `models`, `chosen_model`, `passed`, `cost_usd` and
    `latency_ms` for each route. The parallel route passes if any candidate passes
    and sets `chosen_model` to `null`. The UI highlights both routes tied for
    fastest pass; the CLI marks only the first. The calculations use USD and milliseconds:

    ```text
    selected     0.032793
    both tries   0.006680 + 0.032793 = 0.039473
    parallel     0.006680 + 0.032793 + 0.058390 + 0.081981 = 0.179844
    sequential   15485.0 + 18071.4 = 33556.4 ms
    parallel     max(15485.0, 18071.4, 21628.6, 26859.7) = 26859.7 ms
    ```

    `samples/prompts/curated-arena.sample.json` supplies the problem text for
    display only. `samples/responses/routing-signals.sample.json` supplies the
    checks. No patch was generated or tested here. `src/router/arena.py` uses
    the estimated 1,138 output and 1,929 reasoning tokens with assumed speeds
    per tier. [Experiment 08](../lab-notebook/08-arena.md) explains the timing model.

    The static page reads all five examples from `compare.json`. On the local
    server, `GET /compare` returns `tasks`, `default` and `arenas`.
    `GET /compare?task=t-0001` changes the default, not the set of tasks.

## Why does the same task ID show a different route?

- **Different rule:** The fourth card always checks in order. With the same
  saved checks, `cost-router route-once --task-id t-0003` applies the
  [policy threshold](experiment-atlas.md#selection). This patch reaches `0.75`,
  so the router compares all four and breaks the tie in favor of `balanced-pro`.
- **Different checks:** Pick `t-0003` in the demo's 100-task replay. It uses
  generated checks, not the five fixed examples. There, `balanced-pro` fails
  the tests and the first passing model is `deep-reasoner`.

Now select **Generate** (`t-0001`), or run `cost-router compare --task t-0001`.
For `slugify`, `mini-fast` passes immediately. The first and fourth routes now
use the same model, cost the same and finish together.
