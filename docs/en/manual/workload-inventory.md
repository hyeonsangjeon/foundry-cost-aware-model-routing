# Choose a workload

Pick tasks that fit your question. To simulate a model choice you need task data and check results. To call a model you need prompts. To compare answer quality you also need a grader.

## Check a file before using it

With the [CLI installed](install.md), preview the five coding prompts from the repository root. This command sends nothing to Azure.

```bash
cost-router measure catalog \
  --workload samples/telemetry/curated-arena-live.sample.jsonl \
  --candidates gpt-5.4-mini --pricing samples/pricing/foundry-5series.yaml --n 1
```

Look for `tasks=5  graded=0  ungraded=5`. The `acceptance` text describes a good answer for a human reader. It is not an automatic check. `gpt-5.4-mini` is the candidate used for the estimate, not a model that answered.

Change `--workload` to `samples/workloads/validated-smoke.example.jsonl`. Now `graded=3` means all three rows have a `validation` rule. No responses have been scored. The preview uses older settings and may print a notice about run plans.

**Next:** [Write your own prompts and rules](customize.md), or choose a file below to reproduce an [experiment from the board](../lab-notebook/index.md).

## Which file should I use?

| Goal | File | What it contains |
| --- | --- | --- |
| Simulate routing | `samples/telemetry/mixed-coding-workload.sample.jsonl` | 100 tasks with type, difficulty and token counts. No prompts. Experiments 01–07 use all or part of this set. |
| Compare four strategies offline | `samples/prompts/curated-arena.sample.json` | Five problem descriptions for [experiment 08](../lab-notebook/08-arena.md). The display text is separate from the simulated checks. This is JSON, not a JSONL workload. |
| Inspect past routing decisions | `samples/telemetry/curated-arena-live.sample.jsonl` | Five tasks with a `prompt` and human-readable `acceptance` criteria. Source prompts for experiments 09 and 10. |
| Draft a prompt set | `samples/workloads/curated.template.jsonl` | Three examples of the task format, not benchmark results. |
| Check the prompt format | `samples/workloads/validated-smoke.example.jsonl` | Three prompts with inline rules. The default run-plan template uses this file. |
| Grade code | `benchmarks/original-coding/tasks.jsonl` | The 24 tasks called `curated-24` in experiments 11–13. A separate program grades the answers. |

For `curated-24`, the catalog reports `ungraded=24` because it counts only inline rules. The benchmark instead runs `benchmarks/original-coding/harness/grade.py`. A missing `validation` field alone does not tell you whether historical answers were graded.

## Match a workload to its results

- **01–08:** offline estimates (`measured=false`). The [CLI](cli.md) reads saved checks for five tasks by default. `--synth` generates checks for all 100. The proposed `hero-100-prompts` file does not exist.
- **09–10:** [experiment 09](../lab-notebook/09-live-routing-proof.md) sent five prompts to `model-router`. `gpt-5.4` answered three and `grok-4-1-fast-reasoning` answered two. [Experiment 10](../lab-notebook/10-measured-ledger.md) verified a saved four-way comparison without repeating the paid calls. Answers were not graded.
- **11–13:** three paid Azure runs on the same 24 tasks. Each compared three routing modes with a direct call to `gpt-5.6-sol`, three times per task: 24 × 4 × 3 = **288 planned results** per run.

??? info "Compare the three paid runs"
    Each had a $20 budget. The totals use only results with a known price. Missing prices are not zero, and these totals are not invoices.

    | Experiment | Priced total | Missing prices | Interpretation |
    | --- | ---: | ---: | --- |
    | [11](../lab-notebook/11-router-modes-void.md) | $3.47 | 125 | VOID. Quality mode's grading coverage was 79.2%, below 90%. Missing prices also invalidated the comparison. |
    | [12](../lab-notebook/12-router-modes-measured.md) | $3.27 | 0 | No missing prices. 277 of 288 results could be graded. |
    | [13](../lab-notebook/13-router-modes-rate-card-gap.md) | $4.20 | 12 | The rate card lacked `gpt-5.6-terra`. Balanced mode's cost is incomplete. |

    A paid run can be `measured=true` and still be unsuitable for a savings claim. Twenty-four prompts give directional evidence only. [Microsoft's evaluation guidance](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router#evaluate-model-router-for-your-workload) treats fewer than 30 prompts as directional and recommends at least 100 for more reliable comparisons. Repeats do not create new prompts.

    Agree on the tasks before running them. Changing prompts changes the `workload_fingerprint`; compare like with like using the [measurement protocol](measurement-protocol.md).
