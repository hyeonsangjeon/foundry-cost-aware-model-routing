# Choose a workload

A workload is a file of tasks, and which one you need depends on what you want to find out. To simulate a model choice, you need task data and check results. To call a model you need prompts, and to compare the quality of the answers you need a grader as well.

## Check a file before using it

With the [CLI installed](install.md), run this command from the repository root to preview five coding prompts. It sends nothing to Azure.

```bash
cost-router measure catalog \
  --workload samples/telemetry/curated-arena-live.sample.jsonl \
  --candidates gpt-5.4-mini --pricing samples/pricing/foundry-5series.yaml --n 1
```

The output should include `tasks=5  graded=0  ungraded=5`. Each task in this file has an `acceptance` text that tells a person what a good answer looks like, but no rule that a program can check. `gpt-5.4-mini` is named only so that the command can estimate a cost. It hasn't answered anything.

If you change `--workload` to `samples/workloads/validated-smoke.example.jsonl`, the output shows `graded=3`, because all three tasks in that file have a `validation` rule. No answers are scored at this stage. The command also prints a notice about run plans, because it uses an older way of reading settings.

You can [write your own prompts and rules](customize.md), or pick a file from the table below to reproduce an [experiment from the board](../lab-notebook/index.md).

## Which file to use

| Goal | File | What it contains |
| --- | --- | --- |
| Simulate routing | `samples/telemetry/mixed-coding-workload.sample.jsonl` | 100 tasks with their type, difficulty and token counts, but no prompts. Experiments 01–07 use all or part of this file. |
| Compare four approaches offline | `samples/prompts/curated-arena.sample.json` | The five problem descriptions shown in [experiment 08](../lab-notebook/08-arena.md). The simulated check results are in a separate file. This one is plain JSON, so it can't be used as a JSONL workload. |
| Look at past routing decisions | `samples/telemetry/curated-arena-live.sample.jsonl` | The five tasks behind experiments 09 and 10. Each has the `prompt` we sent and an `acceptance` text for a person to read. |
| Draft a prompt set | `samples/workloads/curated.template.jsonl` | Three example tasks that show the format. They aren't benchmark results. |
| Check the prompt format | `samples/workloads/validated-smoke.example.jsonl` | Three prompts, each with its own rule. The run plan template uses this file by default. |
| Grade code | `benchmarks/original-coding/tasks.jsonl` | The 24 tasks from experiments 11–13, also called `curated-24`. A separate program grades the answers. |

If you preview `curated-24`, the output shows `ungraded=24`, because the preview counts only the rules written in the task file. The benchmark grades these answers with `benchmarks/original-coding/harness/grade.py`. A missing `validation` field on its own therefore doesn't tell you whether the answers from a past run were graded.

## Results from each workload

- Experiments 01–08 are offline estimates (`measured=false`). By default the [CLI](cli.md) reads saved check results for five tasks, and with `--synth` it generates them for all 100. The samples README also lists a `hero-100-prompts` set, but it's only a proposal and the file doesn't exist.
- In [experiment 09](../lab-notebook/09-live-routing-proof.md) we sent five prompts to `model-router`. `gpt-5.4` answered three of them and `grok-4-1-fast-reasoning` answered two. In [experiment 10](../lab-notebook/10-measured-ledger.md) we verified the saved calls of a four-way comparison without paying for them again. We didn't grade the answers in either experiment.
- Experiments 11–13 are three paid Azure runs of the same 24 tasks. Each run compared Model Router's three modes with direct calls to `gpt-5.6-sol` and sent every task through each route three times. That makes 24 × 4 × 3 = 288 planned attempts per run.

??? info "Compare the three paid runs"
    Each run had a $20 budget. The cost column adds up only the replies we could price. The others cost something too, but we had no rate for them. We calculated these figures from recorded usage, so they aren't an Azure invoice.

    | Experiment | Calculated cost | Replies we couldn't price | How to read it |
    | --- | ---: | ---: | --- |
    | [11](../lab-notebook/11-router-modes-void.md) | $3.47 | 125 | Void. Grading coverage for Quality was 79.2%, below the required 90%. The missing rates would have voided the run on their own. |
    | [12](../lab-notebook/12-router-modes-measured.md) | $3.27 | 0 | Every reply could be priced, and 277 of the 288 attempts were graded. |
    | [13](../lab-notebook/13-router-modes-rate-card-gap.md) | $4.20 | 12 | Our rate card had no entry for `gpt-5.6-terra`, so the cost of Balanced is incomplete. |

    A paid run can be labeled `measured=true` without supporting a savings claim. With 24 prompts we can only see a direction. [Microsoft's evaluation guidance](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload) also treats fewer than 30 prompts as directional, and it recommends at least 100 for a more reliable comparison. Repeating a prompt doesn't raise that count.

    Decide on the tasks before you run them. If you change a prompt, the `workload_fingerprint` changes too, and the results shouldn't be compared with runs on the old tasks. The [measurement protocol](measurement-protocol.md) covers which runs can be compared.

## Building it with the Foundry API {#foundry-api}

The code samples send tasks from `curated-24`, and the ones that grade answers use the same grader as experiments 11–13. To pick a task, pass its `id` from the task file to `--task`. `compare_routes.py` has a `--tasks` option instead, which takes a number and sends that many tasks from the top of the file. The first eight tasks there are all easy.

```python title="samples/foundry/grade_code.py"
--8<-- "samples/foundry/grade_code.py:grade"
```

```bash
# Free, on the stand-in server
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini
python samples/foundry/compare_routes.py --tasks 2

# Calls your Azure deployment (billed)
python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini --live
```

```text title="grade_code.py"
answered: gpt-5.4-mini
passed:   False
detail:   toll_schedule([(0, 4, 2), (2, 6, 5)], [(0, 6)]) == [28], expected [24]
```

```text title="First lines from compare_routes.py"
Making 8 calls, 2 on each route.

1/8 span-gaps #1 router-cost: passed
2/8 span-gaps #1 router-balanced: passed
3/8 span-gaps #1 router-quality: passed
4/8 span-gaps #1 direct-premium: passed
5/8 shard-key #1 router-cost: passed
```

A stand-in server on your own machine replies with code from the benchmark, some of it wrong on purpose, so a pass or a fail here says nothing about the model. Two tasks on four routes make eight calls. `--tasks 24 --repeats 3` makes 288, as many as we planned for each of experiments 11–13. `compare_routes.py` has no budget limit, so start with a small number when you add `--live`. You can read [`grade_code.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/grade_code.py) and [`compare_routes.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/compare_routes.py) on GitHub, and the setup steps are in [Foundry API sample code](foundry-samples.md).
