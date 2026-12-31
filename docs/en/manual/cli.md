# Trace a model choice in the CLI

Sometimes the router tries a cheaper model and ends up choosing the next one. This page follows one such task from the first attempt to the final choice. After [installing the CLI](install.md), run the command below from the repository root. It uses sample check results and the default policy, which lists the candidate models for each task type, and it makes no model calls.

```bash
cost-router route-once --task-id t-0004
```

## Read the attempts in order

The JSON lists three `candidates` but only two `attempts`, because the router stopped once the second one passed:

| Candidate | Check result | What the router does |
| --- | --- | --- |
| `swift-coder` | `tests_pass: false` | Tries the next candidate |
| `balanced-pro` | All four checks pass | Accepts it and stops |
| `deep-reasoner` | Not attempted | Nothing, because the candidate before it passed |

The four checks are whether the change applies, whether it compiles, and whether it passes the tests and lint. This trace is in `ordered` mode, where failing any one of them sends the router to the next model. The results here are simulated, so the CLI doesn't compile code or run tests.

`chosen` is `balanced-pro`, and `reason` is `escalated` because the first candidate failed. The `cost_usd` of `0.014663` is the projected cost of the chosen model alone and leaves out the failed attempt. `chosen` can name a model even when nothing passed, so check `accepted` on that attempt too. A `reason` of `no-clean-candidate` means that no candidate passed.

## Compare four approaches on one task

```bash
cost-router compare --task t-0003
```

The task is to turn `1h30m` into 5,400 seconds. `swift-coder` fails on its own. The cheapest approach that passes is to try `swift-coder` and then `balanced-pro`, at a projected $0.03. `premium-max` on its own also passes and finishes sooner in the simulation. Calling all four candidates in parallel passes too, but costs $0.18.

The sequential approach counts only the cost of the selected model, while the parallel one adds up every candidate. Latency is estimated from token counts. [Comparing four approaches on one task](head-to-head.md) goes through the numbers.

To see more decisions, run `cost-router replay`, which prints five of them, or [open the dashboard](dashboard.md).

## Command reference

`cost-router --help` lists the commands, and adding `--help` to a command shows its options. All the examples in this section run without paid calls.

| Command | What it does |
| --- | --- |
| `cost-router replay --json` | Prints the five sample traces as JSON. The summary appears only in the text output. |
| `cost-router replay --synth` | Generates check results for all 100 tasks and prints every decision. |
| `cost-router evals --synth` | Prints the pass rate (`coverage`), the cost, and counts by task type, mode and reason. |
| `cost-router hero --json` | Prints the summary, one highlighted task and the pass criteria. `hero` exits with a nonzero code if a criterion fails. |
| `cost-router compare --json` | Compares four approaches on one task. The default is `t-0003`. Use `--task t-0001` for a different one. |
| `cost-router experiment list` | Lists the names you can give to `experiment run`, such as `curated`. |
| `cost-router experiment run ./experiments/hero.yaml` | Runs an experiment from its [YAML file](experiments.md) instead of by name. |
| `cost-router serve` | Starts the local dashboard. `cost-router hero --serve` also prints a link that starts the simulation. |
| `cost-router proxy --smoke` | Tests the [OpenAI-compatible proxy](openai-proxy.md) with simulated replies. |

??? info "When the same task gets a different model"
    ```bash
    cost-router route-once --task-id t-0003
    cost-router route-once --task-id t-0003 --synth
    ```

    Both traces show `mode: compare`. That is a selection mode, unrelated to the `compare` command above. In this mode the router scores every candidate by the share of checks it passed. If scores are tied, the candidate listed first in the policy wins.

    With the supplied check results, the router selects `balanced-pro`. With `--synth`, the generated results have `balanced-pro` failing its tests, so `deep-reasoner` wins. The two runs differ only in their input, and neither one uses a deployment. Both traces have `labels.measured=false`.

??? example "Change the inputs or compare policies"
    `replay`, `route-once`, `evals`, `policy simulate` and `policy regression` take `--workload` for the tasks (JSONL), `--signals` for the check results (JSON) and `--pricing` for the rates (YAML). With `--synth`, they generate the checks instead of reading `--signals`. If you leave these out, the commands use the bundled samples and illustrative rates.

    ```bash
    cost-router policy show
    cost-router policy validate --policy src/policy/seed_policy.yaml
    cost-router policy diff --candidate samples/policy/candidate.example.yaml
    cost-router policy simulate --policy samples/policy/candidate.example.yaml --synth
    cost-router policy regression --candidate samples/policy/candidate.example.yaml --synth
    ```

    The policy comes from `--policy` if you pass one, then from `COST_ROUTER_POLICY` if it's set, and otherwise from the bundled file. `diff` and `regression` take `--base` and `--candidate` instead. When both policies are scored on the same generated checks, this candidate policy lowers the projected cost, but the pass rate drops from 100% to 93%.

??? example "Save decisions and verify them"
    ```bash
    cost-router replay --synth --ledger reports/routing.jsonl
    cost-router ledger replay --ledger reports/routing.jsonl
    cost-router ledger measured-replay --ledger samples/ledger/arena-measured.ledger.jsonl
    ```

    The first command saves the decisions, and the second replays them and compares the results byte for byte. The last one verifies a separate [record of past Azure calls](ledger.md) without making new ones. You can also use `--ledger` with `hero`, `experiment run curated` and `route-once`.

??? example "Read saved Azure usage and preview model roles"
    ```bash
    cost-router foundry status --json
    cost-router foundry live --json
    cost-router models list
    cost-router models show --fleet samples/fleet/foundry-5series.fleet.yaml
    ```

    `status` shows your Azure settings with the secrets masked. Despite its name, `foundry live` calls Azure only if you add `--live`. Without it, the command reads saved results (`provenance=recorded`, `measured=false`). In those results, `model_counts` shows `gpt-5.4` three times and `grok-4-1-fast-reasoning` twice. The answers weren't graded, and the saved cost leaves out the router's input markup. `--store runs.jsonl` writes this summary to a file and doesn't measure anything new.

    `cost-router models select` opens a menu where you choose a model for each role. You can also set the roles with flags and preview the [assignments](fleet.md):

    ```bash
    cost-router models select --fleet samples/fleet/foundry-5series.fleet.yaml \
      --premium gpt-5.4 --ensemble gpt-5.4-nano,gpt-5.4-mini,gpt-5.4
    cost-router foundry arena --fleet .foundry-fleet.local.yaml
    ```

    `select` writes `.foundry-fleet.local.yaml`. Other commands read that file only when you point to it with `--fleet` or `FOUNDRY_FLEET_PATH`. The second command is only a preview and exits with code `2`, which is expected. Adding `--live` to `foundry live` or `foundry arena` calls Azure and can cost money. For a new comparison on Azure, [preview and approve a run plan](run-plan.md) instead.

## Building it with the Foundry API {#foundry-api}

If you want your own code to do what a CLI command does, start from the sample in the same row. The file names link to the full code on GitHub.

| CLI command | Sample | What the sample does |
| --- | --- | --- |
| `cost-router route-once` | [`choose_approach.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/choose_approach.py) | Uses the task's difficulty to decide whether to try the candidates in order (`ordered`) or call them all (`compare`). |
| `cost-router compare`, `cost-router foundry arena` | [`compare_approaches.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_approaches.py) | Runs one task through five approaches and compares their cost and wait time. The five include every approach from both commands. |
| `cost-router foundry live` | [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py) | Sends one request to Model Router and prints which model answered and the token counts. |
| `cost-router doctor --check-identity` | [`check_access.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/check_access.py) | Checks that you can sign in and reach your Foundry resource, without sending a prompt. With `--resource-id`, it also lists the routing mode of each deployment. |
| `cost-router benchmark plan`, `cost-router benchmark run` | [`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml), [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) | The YAML file is an example run plan to pass to `--config`. It compares Model Router's three modes with direct calls. The Python sample sends tasks through the same four routes, but it has no budget and saves nothing. |
| `cost-router ledger measured-replay` | [`record_calls.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/record_calls.py) | Saves each call to a file, then checks the file by recalculating the hashes and costs. |
| `cost-router proxy` | [`local_then_foundry.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/local_then_foundry.yaml) | A file for `--preset` that makes the proxy try a local model first. Once the resource address and API key are set as environment variables, requests that the local model can't answer go to a Foundry deployment and are billed. Unlike the Python samples, the proxy does this without `--live`. |

Without `--live`, the Python samples talk to a stand-in server on your own machine and cost nothing. [Foundry API sample code](foundry-samples.md) has the install steps and the rest of the samples.
