# Follow a task in the dashboard

Use a browser to see which model the router picked and why. The published demo reads saved data. No installation, account or new model call is needed.

## Explore the offline simulation

[Play the 100-task example](/foundry-cost-aware-model-routing/demo/?run=1)

1. Compare **$2.23** for the most expensive model on each task with **$1.66** for the answers the router selected. Both pass all 100 simulated tasks. Counting all 254 attempts, including failures and discarded answers, brings the routed total to **$3.36**.
2. Under **Why this model?**, select `t-0078`. `mini-fast` passed on the first try, so the router never tried `balanced-pro` or `deep-reasoner`. These are sample names, not deployed models.
3. Choose **Try one task**. The default example, `t-0003`, asks for a change to parse `1h30m`. Here `swift-coder` fails the simulated compile and test checks. The sequential strategy tries `balanced-pro` next and stops when it passes.

The four-way comparison uses five hand-written examples, so a task can differ from the generated 100-task simulation. Both show `measured=false`. Even the response times are estimates. [See the four strategies side by side](head-to-head.md).

## Read a past Azure run

[Open experiment 12](/foundry-cost-aware-model-routing/demo/?view=measured) to compare the **deployment requested** with the **model that answered**. `measured=true` describes the original paid run. Opening this view does not repeat it.

| Request | Model seen in graded responses |
| --- | --- |
| Cost mode (`model-router-cost`) | `grok-4-1-fast-reasoning` in all 68 graded responses |
| Direct call (`gpt-5.6-sol`) | `gpt-5.6-sol` in all 72 |

Cost mode passed **23 of 24 tasks**. With three repeats per task, 68 of 72 attempts could be graded; four timed out. The model counts exclude those timeouts. The [full results](routing-measured-results.md) describe this run only. Costs use recorded tokens and fixed rates, not an Azure invoice.

## Run the offline dashboard locally

After [installing the CLI](install.md), start the server from the repository root:

```bash
cost-router serve
```

Open the printed address, normally `http://127.0.0.1:8000/`. If that port is busy, use the port shown instead. Append `?run=1` or `?autorun` to start automatically. `cost-router hero --serve` prints the autoplay link. Stop with `Ctrl+C`.

In another terminal, check the server:

```bash
curl -s http://127.0.0.1:8000/healthz
```

Expect `status: ok` and `offline: true`. Switch between five examples and 100 generated tasks. The [deployment selector](fleet.md) can also show a recorded comparison (`provenance=recorded`, `measured=false`). Changing a role does **not** change that recording or call the selected deployment.

## Approve a paid Azure run {#approved-run}

This is a separate local screen. You need [Foundry access](foundry-setup.md), the Azure CLI and a [configured run plan](run-plan.md) with deployments, prompts, a rate card and a budget. The unedited template is not ready to run.

```bash
az login
cost-router benchmark plan --config .foundry.local.yaml
cost-router dashboard --live --config .foundry.local.yaml
```

1. Open the private localhost URL printed in the terminal. It contains a session token. Keep it private; sign in from the terminal, not the page.
2. Match `plan_hash` to the reviewed plan. Check the prompts, validation rules, deployments, repeat count, retry limit and budget. The browser shortens long prompts; [preview the full text](customize.md) before approving. Change the budget **in the plan**, then restart and review it again.
3. **Only if you authorize spending**, check the approval box and choose **Approve & run**. Opening the screen is not approval. Without `--config`, the server refuses to start a paid run.
4. Watch progress and cost. Stopping the run cannot recall a request already sent. For a complete, verified measurement, `replay ok`, `summary matches` and `measured` must all be `true`. A partial run can pass verification without being complete. Look for the saved files in `results/cockpit/<run-id>/`.

## More dashboard tools

??? info "Read the other comparisons"
    - The policy lists candidates in order for each task class. The cost versus pass-rate chart compares cheapest only, premium only, [one upfront choice](../lab-notebook/07-model-router.md), trying again after failure and trying every candidate. Here `coverage` is the task pass rate.
    - [Policy comparison](../lab-notebook/03-coverage-cliff.md): removing expensive alternatives in the `cost-cut` example lowers the pass rate from 100% to 67%.
    - [Candidate threshold](../lab-notebook/06-fanout-dial.md): on six tasks, raising `compare_min_value` from 0 to 1.01 takes the [extra cost of parallel comparisons](../lab-notebook/05-ensemble-fanout.md) from about $0.36 to $0. The selected answers cost the same, and sequential retries still cost money.
    - Experiment details show the checks and costs for each configuration. History on the published site is a fixed sample, not your local run history.

??? example "Query the local service"
    | Method and path | Result |
    | --- | --- |
    | `GET /` or `GET /dashboard` | Dashboard HTML |
    | `GET /healthz`, `GET /policy` | Server status or model order by task class |
    | `GET /replay?synth=true` | Traces and summary for 100 tasks; omit the query for five |
    | `GET /compare?task=t-0003` | Four strategies on one task |
    | `GET /regression`, `GET /fanout-sweep` | Policy comparison or threshold results |
    | `GET /experiments` | Offline metrics and checks |
    | `GET /experiment?name=curated` | Run one offline experiment and add a history row |
    | `GET /metrics/history` | Local experiment history |
    | `GET /fleet`, `POST /fleet/run` | List deployments or validate roles and return a recording |
    | `POST /route`, `POST /batch-route` | Route one `task` or several `tasks` from JSON |

    ```bash
    curl -s "http://127.0.0.1:8000/replay?synth=true" | head -c 400
    ```

??? example "Export the demo or run a container"
    ```bash
    python scripts/build_static_site.py cost-router-dashboard en
    ```

    The export uses relative JSON links and includes the read-only experiment 12 snapshot. Use `ko` instead of `en` for Korean. It has no local deployment selector or paid-run controls.

    To run the offline server in Docker instead, use `make docker-build`, then `make docker-run` (port 8000 by default).
