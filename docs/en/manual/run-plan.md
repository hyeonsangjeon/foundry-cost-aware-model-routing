# Review a run before spending

`benchmark plan` shows how many prompts a run would send, which deployments would receive them and
how much spending you'd be approving. It doesn't contact Azure. Printing a plan isn't permission to
run it, and a paid run always needs explicit approval first.

## Preview the sample

Run this from the repository root. It needs no credentials or local configuration.

```bash
cost-router benchmark plan --config foundry.example.yaml
```

The preview includes these lines:

```text
  live_ready        : no
  run_mode          : smoke
  arms              :
    - router-smoke  (model_router, provider=openai, deployment=model-router)
```

```text
    planned cells   : 3
    worst-case reservation : $0.10 (whole ceiling reserved before dispatch)
```

The sample checks that the connection works and doesn't measure quality. It would send three
prompts to `model-router`, once each: write `slugify`, summarize a repository as JSON, and fix
`parse_duration`. Three tasks, one arm (the router) and one repeat make three planned results, which
the output calls cells. The plan can't tell you which model would answer each prompt.

The template allows 256 output tokens per request and no retries. The $0.10 is the spending limit
you'd be approving, and it isn't an estimate of what the run would cost. You can preview a plan with
only that limit, but to send the requests from the CLI you also need a rate card, even in `smoke`
mode.

## Choose what to compare

After you [set up Foundry](foundry-setup.md), run `cost-router config init` once and edit the
`.foundry.local.yaml` file it creates. Leave the committed example as it is. The command won't
replace an existing file unless you add `--force`.

Each entry in `arms` is one of the options you're comparing, and every arm gets the same prompts.
Models you picked with the [older role selector](fleet.md) aren't copied into this list. The four
arms below compare the three Model Router modes with direct calls, as in
[experiment 12](../lab-notebook/12-router-modes-measured.md). Replace the deployment names and
example versions with values you've checked.

```yaml title="samples/foundry/four_routes.example.yaml"
--8<-- "samples/foundry/four_routes.example.yaml:arms"
```

| What you want to know | Where to look |
| --- | --- |
| Which arm a result belongs to | Give every arm its own `id` and `requested_model`. The trace shows `requested_model` as `candidate_model`. |
| What Azure receives | `deployment` is the name the request goes to. `expected` lists the settings that deployment should have, so they can be checked. It doesn't change them. |
| Which model answered | In a v2 trace, look at `pricing.resolved_model`. For Cost it can say `grok-4-1-fast-reasoning`. If the provider doesn't name a model, the field can fall back to the name you requested, so a deployment name there doesn't tell you which model answered. |

## Review the local file

For a graded comparison, set `run_mode: benchmark`. Then fill in these fields under `benchmark` and
go through the values with the operator who approves the run.

| Field | What to decide |
| --- | --- |
| `workload`, `grader` | Read the prompts themselves as well as the task IDs. To grade answers by running the code, use `kind: exec-signals` and a workload with `harness/grade.py` next to it, such as `benchmarks/original-coding/tasks.jsonl`. Without that, results can end up ungraded. |
| `repetitions`, `max_output_tokens`, `retry.max_retries` | The number of planned results is tasks × arms × repeats. Each one can take from 1 to `1 + max_retries` attempts, so leave room for retries in the budget. |
| `rate_card`, `budget_usd` | Use a [v2 rate card](measurement-protocol.md#61-v1-vs-v2) that you've reviewed for the dates and models in this run. Set a budget above zero and `smoke_authorization_ceiling_usd: null`. |
| `estimand` | Write down how you'll analyze the results: the unit you compare, how repeats and failures count, the denominator, the cost per passed task and the paired statistic. The runner records this block and doesn't enforce it. |
| `preregistration` | Commit your [decision rules](measurement-protocol.md) before you see any results. Then enter the file's `path`, Git `blob` and `commit`. |

Sign in with Microsoft Entra ID and keep credentials out of the YAML. The live client reads
exported variables and `.env` separately from the plan, so check that they point to the same
resource, authentication method and API version. Once every placeholder is replaced, set
`template: false` and preview the plan again.

```bash
cost-router doctor --config .foundry.local.yaml
cost-router benchmark plan --config .foundry.local.yaml
```

`live_ready: yes` means an endpoint is set and the config is no longer marked as a template. It
doesn't tell you whether you can sign in. The preview also prints a `plan_hash`, which is what the
operator approves. Before anyone approves it, confirm the budget, storage location, privacy settings
and permissions.

During a run, the CLI adds up the calls it could price. Before it starts each cell it compares that
total with the budget, and it stops once the total has reached the limit. A call in flight or a call
with no rate can add cost that isn't in the total, so a local budget can't cap the final Azure
invoice.

??? note "What changes the plan hash"
    `benchmark plan --json` prints `execution`, `sources` and the display settings. The `plan_hash`
    is a SHA-256 hash of the normalized `execution` block and nothing else. That block covers the
    mode, deployment settings, hashes of the workload and rate card, budget, repeats, output limit,
    retries, timeouts, analysis and grading, preregistration, seed, privacy and storage. Even
    editing a comment in the rate card can change the hash, but switching the display language
    can't.

    Paths to the workload, rate card and preregistration are relative to the config file. When a
    setting can come from more than one place, a command-line flag wins, then the YAML file, then an
    exported variable, then the default. Language has its own order: `--locale`,
    `COST_ROUTER_LOCALE`, `display.locale`, then `en`. The plan shortens an HTTPS endpoint to
    `scheme://host[:port]` and rejects one with credentials in it. Hostnames, resource IDs,
    deployment names and paths can still identify your environment, so remove them before you share
    a plan.

    The default read timeout is 90 seconds. `overall_timeout_seconds: 120` goes into the hash, but it
    never stops a call. Requests go out by task, then repeat, then arm. Setting `random_seed` doesn't
    make Azure's replies repeatable.

??? note "Which version of the preregistration gets checked"
    The preview shows the preregistration values from your config without checking them. Before a
    paid CLI benchmark, the runner checks that the file was committed before the run started and that
    `git rev-parse <commit>:<repo-path>` returns the blob you entered. It checks that Git object and
    doesn't compare it with your working copy. The run is blocked if a value is missing, if the blob
    doesn't match or if your clone doesn't have the Git history. Missing history alone doesn't mean
    the file was edited, so restore it and try again.

## Get approval before a paid run {#stop-here-unless-spending-is-explicitly-approved}

Without `--live`, `benchmark run` (in benchmark mode) and `benchmark smoke` only show a preview, and
they exit with code 2. For an offline check that exits successfully, use `benchmark plan`. An
estimate from `measure run` can't be used to approve a live run.

??? warning "Run a paid CLI benchmark only after the operator approves it"
    This command sends prompts to Azure and can incur charges. Use the exact `sha256:…` value the
    operator reviewed. If the preview used flags such as `--budget-usd` or `--max-output-tokens`,
    repeat them unchanged.

    ```bash
    cost-router benchmark run --config .foundry.local.yaml \
      --live --approve-plan 'sha256:<reviewed-hash>'
    ```

    A connection test with `benchmark smoke` needs its own reviewed plan and its own approval. If
    the hash is missing or out of date, the CLI stops with exit code 1 before it creates the client.
    When anything in the plan changes, review it again and get a new approval. The
    [local browser run screen](dashboard.md#approved-run) also needs a plan and explicit approval.
    Keep its session URL private.

After the run, check that the hash in `manifest.json` matches the one that was approved. The file is
under `results/local/run/<run-id>` or `results/local/smoke/<run-id>`. Keep the raw answers private,
and [replay the saved run](ledger.md) before you use its totals.

## Building it with the Foundry API {#foundry-api}

The `arms` above are part of `four_routes.example.yaml`, a plan for sending 24 coding tasks through
four routes, three times each. Its repeats, output limit, budget and timeouts are the ones we used in
[experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md). You can preview it without
changing anything.

```bash
# Reads local files and sends nothing to Azure
cost-router benchmark plan --config samples/foundry/four_routes.example.yaml
```

The preview includes these lines:

```text
    planned cells   : 288
    worst-case reservation : $20.00 (rate-derived reservation bounded by budget_usd)
```

The $20.00 is the budget set in the file, and it's the spending limit you'd be approving. To use this
plan for your own measurement, copy the file to `.foundry.local.yaml` in the repository root instead
of running `config init`, and remove `../../` from the `workload` and `rate_card` paths. Fill in the
rest as described above.

??? example "Repeats, output limit, budget and timeouts from the `benchmark` block"

    ```yaml title="samples/foundry/four_routes.example.yaml"
    --8<-- "samples/foundry/four_routes.example.yaml:limits"
    ```

If your own program makes the calls, it has to keep to the budget itself. Before each new call,
`cost-router benchmark run` compares only the total so far with the budget, so its last call can go
over. The sample below first sets aside the most the next call could cost, and it stops if that
doesn't fit in what's left. Neither of them caps the Azure invoice.

```python title="samples/foundry/budget_limit.py"
--8<-- "samples/foundry/budget_limit.py:budget"
```

??? example "Working out the most a request could cost"

    ```python title="samples/foundry/budget_limit.py"
    --8<-- "samples/foundry/budget_limit.py:reserve"
    ```

```bash
python samples/foundry/budget_limit.py --budget 0.40          # free, on the stand-in server
python samples/foundry/budget_limit.py --budget 0.40 --live   # calls your Azure deployment (billed)
```

```text
Making up to 6 calls to model-router with a budget of $0.40.

span-gaps       reserved $0.3757, cost $0.0004, $0.3996 left
shard-key       reserved $0.3753, cost $0.0004, $0.3992 left
clamp-reading   reserved $0.3759, cost $0.0174, $0.3818 left
trim-silence    reserved $0.3755, cost $0.0165, $0.3653 left
running-parity  not sent, because it could cost $0.3761

calculated cost  $0.0347
```

The first four requests cost $0.0347 in all and left $0.3653. The fifth could have cost up to $0.3761,
so the sample didn't send it. That maximum assumes that the most expensive model on the rate card
answers and uses the whole output limit. The costs are examples, because a stand-in server on your own
machine makes up the token counts.

The full files are [`four_routes.example.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/four_routes.example.yaml)
and [`budget_limit.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/budget_limit.py).
The scripts that create the deployments are in [Foundry API sample code](foundry-samples.md) with
the other samples.
