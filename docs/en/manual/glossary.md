# Glossary

In experiment 12, `router-cost` had a pass rate of 95.8% and a grading coverage of 94.4%. Both are
correct, because they count different things. The pass rate counts tasks that were solved, and
grading coverage counts replies that could be graded.

## Pass rate and grading coverage { #denominators }

An **arm** is one of the options compared in a run, and every arm gets the same tasks under the same
plan. The pages about experiments 11–13 call each arm a route. A **cell** is one task on one arm in
one repeat. Each of those experiments planned 24 tasks × 4 arms × 3 repeats = 288 cells, or 72 per
arm. Retrying a request adds an attempt, but the number of planned cells stays the same.

| Metric | Numerator / denominator | Example |
| --- | --- | --- |
| Offline pass rate (`coverage`) | Tasks that passed / tasks in the run | Experiment 03, reduced policy: 67/100 = 67% |
| Measured pass rate (`pass_rate`) | Tasks that passed in a majority of repeats / tasks planned for the arm | Experiment 12, `router-cost`: 23/24 = 95.8% |
| Grading coverage | Cells graded as pass or fail / planned cells | Experiment 12, `router-cost`: 68/72 = 94.4%. All arms: 277/288 = 96.18% |
| Accepted among graded cells | Cells that passed / graded cells | Experiment 12, all arms: 274/277 = 98.917% |

A task that passes twice and times out once counts as solved, because two passes out of three are a
majority. Its grading coverage is 2/3, since the timeout left nothing to grade. Both graded cells
passed, so acceptance among graded cells is 2/2. An answer that is graded and fails counts toward
grading coverage. A cell with no verdict doesn't.

??? info "JSON fields for each rate"
    In the [experiment 12 data](/foundry-cost-aware-model-routing/assets/03d/published.json),
    the keys under `by_candidate` and `coverage_by_arm` are deployment names.

    | Field | What it holds |
    | --- | --- |
    | `result.quality.by_candidate.<deployment>.pass_rate` | Task pass rate for the arm |
    | `result.coverage_by_arm.<deployment>.coverage` | Grading coverage for the arm. Each arm has to reach 90% on its own. |
    | `result.grading.coverage` | Grading coverage for the whole run |
    | `result.coverage.coverage` | Accepted among graded cells. `measure verify` checks `min_coverage` against this field. |

    In offline experiment YAML, `expect.min_coverage` is checked against the task pass rate. It
    doesn't tell you how many answers were graded.

## Arm, deployment and backend { #experiment-arm-labels }

The arm is the option being compared, and the deployment is the name the client puts in the request.
The backend is the model that answers, as reported in `response.model`. Other pages usually say "the
model that answered". In experiment 12, for example, all 68 graded replies for `router-cost` came
from `grok-4-1-fast-reasoning`.

| Arm in 11–13 | Request | Deployment |
| --- | --- | --- |
| `router-cost` | Model Router in Cost mode | `model-router-cost` |
| `router-balanced` | Model Router in Balanced mode | `model-router` |
| `router-quality` | Model Router in Quality mode | `model-router-quality` |
| `direct-premium` | Direct call, no router | `gpt-5.6-sol` |

The offline experiments use similar names with a different meaning. Their baselines `cost`,
`balanced` and `quality` pick the first, middle and last candidate on the
[list for the task type](experiment-atlas.md#candidates). When a list has four candidates, `balanced`
takes the third. For a repository patch that is `deep-reasoner`, even though `balanced-pro` is also
on the list. The `all_premium` baseline takes the last candidate for each task type and is unrelated
to `direct-premium`.

## Cost terms { #costs }

| Term | Meaning |
| --- | --- |
| Single call | One candidate is picked once, before any checks run. The offline `single_call` approach picks it from the task value, a score based on difficulty, size and type. |
| Ordered checks | Candidates are tried in order until one passes. The ones that failed before it count as attempts too. |
| Fan-out | All candidates for a task are checked in parallel. `fanout.tax_ratio` is the cost of all candidates divided by the cost of the selected ones, on fan-out tasks only. |
| Selected cost and all attempts | The offline `total_cost_usd` counts one selected candidate per task. The [sum of all attempts](projection-results.md#accounting) counts every candidate that was checked, including the failed ones in ordered checks. |
| Cost per pass | The cost we could calculate for an arm divided by the number of tasks it passed. It doesn't use the number of passing replies. |
| Composite pricing | The [v2 rate card](measurement-protocol.md#61-v1-vs-v2) adds the router's markup for input tokens to the rates of the backend. A direct call has no router markup. |
| Cost-complete | `cost_complete=true` means every recorded reply could be priced. When a rate is missing, the cost is recorded as `cost_usd=null` rather than zero, and we don't claim a saving for that arm. The code calls this fail-closed. |

A percentage point (pp) is the unit for the difference between two rates, so 24/24 and 23/24 are
4.17 pp apart. A saving is the difference between two costs divided by the cost you are comparing
with, calculated before rounding. In [experiment 12](routing-measured-results.md), `router-cost`
cost 95.2% less than `direct-premium` and 95.8% less than `router-quality`. In
[experiment 13](../lab-notebook/13-router-modes-rate-card-gap.md), it cost 94.7% less than
`router-quality`.

??? note "Labels for evidence and settings"
    - `measured=false` marks results from synthetic data, as in experiments 01–08. `measured=true`
      marks a run that recorded real calls and their usage. The label doesn't mean that the costs
      match an Azure invoice or that every answer was graded. `provenance` tells `live` calls,
      `recorded` captures and `test` clients apart. Replaying a recording isn't a new measurement.
    - `evidence_tier=directional` means the results come from a small set of tasks in one
      environment. Experiments 09–10 used five tasks and 11–13 used 24, which is too few to say how
      the models perform in general. `03D` in file names refers to experiments 11–13.
    - A [fleet](fleet.md) is the list of deployments and the role each one has in a comparison.
    - [`plan_hash`](run-plan.md) is a hash of the complete run plan, including the tasks and rates.
    - An [audit ledger](ledger.md) adds each new record at the end and links it to the previous one
      with a hash. We use it to check decisions and recalculate costs.

If you quote a result, give the experiment number, what the result was compared with and what the
percentage counts. [How to read the results](../honesty.md) explains what each run can and can't
tell you.

## Building it with the Foundry API {#foundry-api}

This table shows where some of the terms on this site appear in the sample code.

| Term | In the code | File |
| --- | --- | --- |
| Arm, or route | `ROUTES` pairs the name of each route with the deployment it calls. | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) |
| Deployment | `model=deployment` in the request | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| Backend, or the model that answered | `response.model` in the reply | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| Output limit | `max_completion_tokens` in the request. With GPT models, reasoning tokens count toward it too. | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| Cached tokens and reasoning tokens | `cached` and `reasoning` in `reply.tokens`. Cached tokens are part of `input`, and reasoning tokens are left out of `output`. | [`foundry_client.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/foundry_client.py) |
| Measured pass rate | `tasks_passed()` counts the tasks that passed in more than half of their repeats. | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) |
| Grading coverage | `table_row()` counts the results whose `passed` isn't `None`. An empty reply or a failed request leaves `passed` as `None`. | [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) |
| Composite pricing | `include_router_markup=router` adds the router's markup for input tokens, but only to calls that went through the router. | [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py) |
| Missing rate | `cost_of()` returns `None`, and the samples don't print a total that includes that call. | [`calculate_cost.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/calculate_cost.py) |

The deployment, the model that answered and the output limit all appear in `ask()`, the function that
sends the request.

```python title="samples/foundry/foundry_client.py"
--8<-- "samples/foundry/foundry_client.py:ask"
```

`compare_routes.py` sends one task through the four routes. A small stand-in server on your own machine
answers unless you add `--live`. For each route, the output shows how many tasks passed, how many answers
were graded, the cost and which models answered.

```bash
python samples/foundry/compare_routes.py          # free, on the stand-in server
python samples/foundry/compare_routes.py --live   # 4 calls to your Azure deployments (billed)
```

[Foundry API sample code](foundry-samples.md) covers installation and has the rest of the samples.
