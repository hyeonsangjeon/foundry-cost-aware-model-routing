# Follow a task in the dashboard

The dashboard shows which model the router picked for each task and why. The published demo runs in your browser on saved data. It needs no install or sign-in and makes no model calls.

## Explore the offline simulation

[Open the 100-task example](/foundry-cost-aware-model-routing/demo/?run=1). It starts playing when the page loads.

1. Start with the two costs: $2.23 for the most expensive candidate on every task, and $1.66 for the answers the router selected. Both pass all 100 simulated tasks. The router also made attempts that failed or weren't used. With all 254 attempts counted, its total is $3.36.
2. Under **Selection steps for one task**, select `t-0078`. `mini-fast` passes on the first try, so the router never gets to `balanced-pro` or `deep-reasoner`. All three are sample names, not deployed models.
3. Choose **Try one task**. The default example, `t-0003`, asks for a patch that can parse `1h30m`. `swift-coder` fails the simulated compile and test checks. The sequential approach then tries `balanced-pro`, which passes, and stops.

The four-way comparison uses hand-written check results for five examples, while the 100-task simulation generates its own. The same task can therefore come out differently in the two. Both show `measured=false`, and the response times are estimates as well. [Comparing four approaches on one task](head-to-head.md) puts the four side by side.

## Read a past Azure run

[Open experiment 12](/foundry-cost-aware-model-routing/demo/?view=measured) to compare the deployment we requested with the model that answered. This data is marked `measured=true` because it comes from a paid run. Opening the view doesn't run it again.

| Request | Model named in the graded replies |
| --- | --- |
| Cost mode (`model-router-cost`) | `grok-4-1-fast-reasoning` in all 68 |
| Direct call (`gpt-5.6-sol`) | `gpt-5.6-sol` in all 72 |

Cost mode passed 23 of 24 tasks. We ran each task three times, and four of those 72 attempts timed out, so the first row counts only the 68 that were graded. The costs in this view come from recorded tokens and fixed rates, not from an Azure invoice. All of these numbers describe one run, and [Results for 24 tasks on four routes](routing-measured-results.md) has the rest of them.

The dashboard only displays these results. To send tasks through the same four routes yourself, use the sample [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py). [Foundry API sample code](foundry-samples.md) explains how to run it.

## Run the offline dashboard locally

After [installing the CLI](install.md), start the server from the repository root:

```bash
cost-router serve
```

Open the address it prints, normally `http://127.0.0.1:8000/`. If that port is busy, the server uses another one and prints that address instead. Add `?run=1` or `?autorun` to the address if you want the simulation to start when the page loads. `cost-router hero --serve` prints a link with that included. Press `Ctrl+C` to stop the server.

To check that the server is up, run this in another terminal:

```bash
curl -s http://127.0.0.1:8000/healthz
```

The reply should include `status: ok` and `offline: true`. In the dashboard you can switch between the five examples and the 100 generated tasks. The local version also has a [deployment selector](fleet.md), which can show a saved comparison of Azure deployments (`provenance=recorded`, `measured=false`). Changing a role there leaves the saved numbers as they are and doesn't call the deployment you select.

## Approve a paid Azure run {#approved-run}

Paid runs use a separate screen, which is available only on your own machine. You need [Foundry access](foundry-setup.md), the Azure CLI and a [run plan](run-plan.md) that sets the deployments, prompts, rate card and budget. A new plan starts out as a template, which can't be run until you've filled it in.

```bash
az login
cost-router benchmark plan --config .foundry.local.yaml
cost-router dashboard --live --config .foundry.local.yaml
```

1. Open the localhost URL printed in the terminal. It contains a session token, so keep it private. You sign in to Azure in the terminal, with the first command above, and never on this page.
2. Check that `plan_hash` is the one the second command printed for the plan you reviewed. Go over the prompts, validation rules, deployments, repeat count, retry limit and budget as well. The page shortens long prompts, so [preview the full text](customize.md) before you approve. If the budget has to change, change it in the plan file, restart the server and review the plan again.
3. **Only if you authorize the spending**, check the approval box and choose **approve & run**. This is the step that costs money. Opening the screen doesn't count as approval, and a server started without `--config` refuses to start a paid run.
4. The page shows progress and cost during the run. You can stop it, but a request that has been sent can't be recalled. The measurement is complete and verified only if `replay ok`, `summary matches` and `measured` are all `true`. A partial run can pass verification without being complete. The files are saved in `results/cockpit/<run-id>/`.

## More dashboard tools

??? info "Read the other comparisons"
    - The policy section lists the candidates for each task type, cheapest first. The chart of cost against pass rate compares five approaches: the cheapest candidate only, the most expensive candidate only, [picking once](../lab-notebook/07-model-router.md), trying the next model after a failure, and calling every candidate. `coverage` means the task pass rate here.
    - The [policy comparison](../lab-notebook/03-coverage-cliff.md) uses the `cost-cut` example, a policy without the two most expensive models. With it, the pass rate falls from 100% to 67%.
    - The [threshold comparison](../lab-notebook/06-fanout-dial.md) uses six tasks. Raising `compare_min_value` from 0 to 1.01 brings the [extra cost of calling every candidate](../lab-notebook/05-ensemble-fanout.md) down from about $0.36 to $0. The selected answers cost the same either way. At the higher setting the router tries models in order, and the attempts that fail also cost money.
    - The experiment details show the checks and costs for each configuration. The history on the published site is a fixed sample. Your own runs appear only in the local dashboard.

??? example "Send requests to the local server"
    | Method and path | Result |
    | --- | --- |
    | `GET /` or `GET /dashboard` | Dashboard HTML |
    | `GET /healthz`, `GET /policy` | Server status, or the model order for each task type |
    | `GET /replay?synth=true` | Traces and summary for 100 tasks, or for five if you leave out the query |
    | `GET /compare?task=t-0003` | Four approaches on each of the five examples, with `t-0003` as the default |
    | `GET /regression`, `GET /fanout-sweep` | Policy comparison, or results at each threshold |
    | `GET /experiments` | Offline metrics and checks |
    | `GET /experiment?name=curated` | Runs one offline experiment and adds a row to the history |
    | `GET /metrics/history` | Local experiment history |
    | `GET /fleet`, `POST /fleet/run` | Lists the deployments, or checks the roles and returns the saved comparison |
    | `POST /route`, `POST /batch-route` | Routes one `task`, or several `tasks`, sent as JSON |

    ```bash
    curl -s "http://127.0.0.1:8000/replay?synth=true" | head -c 400
    ```

??? example "Export the demo or run a container"
    ```bash
    python scripts/build_static_site.py cost-router-dashboard en
    ```

    This writes the page and its JSON files to the folder named in the command. The page loads the JSON through relative links and includes the saved results of experiment 12, which are read-only. For the Korean version, use `ko` instead of `en`. The export leaves out the deployment selector and the paid-run controls.

    To run the offline server in Docker, run `make docker-build` and then `make docker-run`. It uses port 8000 by default.
