# Trace a model choice in the CLI

Find out why the router tried a cheaper model but chose the next one. After [installing the CLI](install.md), run this from the repository root with the default policy. It reads sample check results, not a model API.

```bash
cost-router route-once --task-id t-0004
```

## Read the attempts in order

The JSON lists three `candidates` but only two `attempts`:

| Candidate | Check result | Decision |
| --- | --- | --- |
| `swift-coder` | `tests_pass: false` | Try the next candidate. |
| `balanced-pro` | All four checks pass | Accept and stop. |
| `deep-reasoner` | Not attempted | Already have a passing result. |

In `ordered` mode, a failure to apply the change, compile, pass tests or pass lint is enough to try the next model. These are **simulated checks**. The CLI does not compile code or run tests here.

`chosen` is `balanced-pro` and `reason` is `escalated`. Its `cost_usd` of `0.014663` is the selected model's estimate, not the sum of attempts. Check `accepted` on the chosen attempt too: `no-clean-candidate` means none passed, even if a model is named.

## Compare one problem four ways

```bash
cost-router compare --task t-0003
```

The task is to parse `1h30m` as 5,400 seconds. `swift-coder` alone fails. Trying it first, then `balanced-pro`, gives the lowest **passing** estimate ($0.03). `premium-max` alone passes sooner in the simulation. Trying all four candidates in parallel costs $0.18 in the same example.

The sequential strategy prices only the selected model; the parallel strategy sums every candidate. Latency is estimated from token counts, not timed. [Compare all four strategies](head-to-head.md).

**Next:** run `cost-router replay` for five decisions, or [inspect them in the dashboard](dashboard.md).

## Command reference

Use `cost-router --help` or append `--help` to a command. All examples below work without paid calls.

| Command | What to check |
| --- | --- |
| `cost-router replay --json` | The five sample traces and their summary. |
| `cost-router replay --synth` | Generated check results for all 100 tasks. |
| `cost-router evals --synth` | Pass rate (`coverage`), cost and counts by class, mode and reason. |
| `cost-router hero --json` | Summary, representative task and pass criteria. `hero` exits nonzero if a criterion fails. |
| `cost-router compare --json` | One task, four strategies. Defaults to `t-0003`; try `--task t-0001`. |
| `cost-router experiment list` | Names available to `experiment run`, such as `curated`. |
| `cost-router experiment run ./experiments/hero.yaml` | Run by [YAML file](experiments.md) instead of by name. |
| `cost-router serve` | Local dashboard. `cost-router hero --serve` also prints a link that starts the simulation. |
| `cost-router proxy --smoke` | Test the [OpenAI-compatible proxy](openai-proxy.md) with simulated responses. |

??? question "Why does the same task sometimes choose a different model?"
    ```bash
    cost-router route-once --task-id t-0003
    cost-router route-once --task-id t-0003 --synth
    ```

    Both traces use `mode: compare`, **not** the four-strategy `compare` command. The policy scores every candidate by the fraction of checks passed. Ties go to the first in policy order.

    The supplied results select `balanced-pro`. With `--synth`, its simulated tests fail and `deep-reasoner` wins. The input changed, not the deployment. Both traces have `labels.measured=false`.

??? example "Change the inputs or compare policies"
    `replay`, `route-once`, `evals`, `policy simulate` and `policy regression` accept `--workload` (JSONL), `--signals` (check results in JSON), `--pricing` (YAML) and `--synth` (generate checks instead of reading `--signals`). Omit them for the bundled samples and illustrative rates.

    ```bash
    cost-router policy show
    cost-router policy validate --policy src/policy/seed_policy.yaml
    cost-router policy diff --candidate samples/policy/candidate.example.yaml
    cost-router policy simulate --policy samples/policy/candidate.example.yaml --synth
    cost-router policy regression --candidate samples/policy/candidate.example.yaml --synth
    ```

    `--policy` takes precedence over `COST_ROUTER_POLICY`, then the bundled policy. `diff` and `regression` take `--base` and `--candidate` instead. On shared synthetic checks, this candidate cuts projected cost but lowers the pass rate from 100% to 93%.

??? example "Save decisions and verify them later"
    ```bash
    cost-router replay --synth --ledger reports/routing.jsonl
    cost-router ledger replay --ledger reports/routing.jsonl
    cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
    ```

    `--ledger` also works on `hero`, `experiment run curated` and `route-once`. The first verification compares the stored decisions byte for byte. The last checks a separate [record of earlier Azure calls](ledger.md), not new usage.

??? example "Inspect stored Azure usage and preview deployment choices"
    ```bash
    cost-router foundry status --json
    cost-router foundry live --json
    cost-router models list
    cost-router models show --fleet samples/fleet/foundry-5series.fleet.yaml
    ```

    `status` masks secrets. Despite its name, `foundry live` **without** `--live` reads a recording (`provenance=recorded`, `measured=false`). `model_counts` shows `gpt-5.4` three times and `grok-4-1-fast-reasoning` twice. Answers weren't graded. The historical cost omits the router's input markup. `--store runs.jsonl` saves the summary, not a new measurement.

    `cost-router models select` opens a menu. Or set roles directly and preview the [deployment assignments](fleet.md):

    ```bash
    cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
      --premium gpt-5.4 --ensemble gpt-5.4-nano,gpt-5.4-mini,gpt-5.4
    cost-router foundry arena --fleet .foundry-fleet.local.yaml
    ```

    `select` writes `.foundry-fleet.local.yaml`. Use `--fleet` or `FOUNDRY_FLEET_PATH` to read it. The preview exits with code `2` by design. Adding `--live` to `foundry live` or `foundry arena` can incur charges. For a new Azure comparison, [preview and approve a run plan](run-plan.md) instead.
