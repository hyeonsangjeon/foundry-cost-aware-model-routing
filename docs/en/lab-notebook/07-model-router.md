# 07 What does a single choice miss?

On the 100 coding tasks from [01](01-hero.md), picking a model **before** seeing the checks gave a **52%** pass rate.
Waiting for the checks before committing to a result gave **100%**. Sometimes the single choice missed
a cheaper model that would have passed immediately.

This is a generic single-call rule, not a product benchmark. The models are synthetic aliases. We made no live calls and scored both strategies offline (`measured=false`).

## Two ways to miss a passing model

Both tasks below scored 0.55 and had the same three candidates. The single-call rule picked
the middle one, `swift-coder`, for both.

| Task | Pick once (`single_call`) | Check before accepting (`mix`) |
| --- | --- | --- |
| `t-0002` Write code | `swift-coder` failed compilation and lint. Stop. | `mini-fast` failed lint. `swift-coder` also failed. **`balanced-pro` passed.** |
| `t-0016` Write tests | `swift-coder` failed compilation. Stop. | **`mini-fast` passed** on the first try. No need to try `swift-coder`. |

Of the 48 tasks the single choice missed, **45** passed after the other strategy retried and **3** passed
on its first try. The two strategies differed in where they started as well as whether they could retry.

!!! note "A gap of 48 percentage points, but at what cost?"
    The single picks cost **$1.59** and the selected results after checks cost **$1.66** (4.5% more).
    The latter excludes failed and discarded attempts. Pricing all 254 attempts gives **$3.36**.
    The generated checks guarantee a pass for the last candidate in each class, not for a real model.

??? info "Which models were selected across all 100 tasks?"
    For `N` candidates ordered by price, `single_call` uses the zero-based position `min(floor(value × N), N − 1)`.
    The score (`value`) comes from difficulty, change size and task type. `mix` tried candidates in order
    on 74 tasks and compared them all on 26.

    | Synthetic alias | Picked once | Of those, passed | Selected after checks, all passed |
    | --- | ---: | ---: | ---: |
    | `mini-fast` | 31 | 12 | 19 |
    | `swift-coder` | 23 | 7 | 14 |
    | `balanced-pro` | 20 | 11 | 34 |
    | `deep-reasoner` | 19 | 15 | 26 |
    | `premium-max` | 7 | 7 | 7 |

    ![The generic single-call rule passes 52 of 100 synthetic tasks and the checked strategy passes 100](/foundry-cost-aware-model-routing/assets/gif/model-router.gif)

    For comparison, the cheapest candidate alone passed 22% at $0.19. The most expensive alone passed 100% at $2.23, and [pricing every candidate](05-ensemble-fanout.md) gave 100% at $4.23. [Compare the strategies in the demo](/foundry-cost-aware-model-routing/demo/?run=1).

## What if we already have a list of choices? {#measurement-adapter}

In a separate check, `cost-router foundry router --json` reads an [illustrative list of choices](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/responses/model-router-choices.sample.json) offline.
The list uses `balanced-pro` twice, `deep-reasoner` twice and `premium-max` once.
On the [five tasks from 02](02-curated.md), those choices give 5 passes for $0.127136, versus
3 passes for $0.087030 with the generic rule.

`labels.decisions=recorded` describes the source of the choices, not measured costs or grades.
The adapter falls back to the generic rule for missing or unknown model names.
[09](09-live-routing-proof.md) shows what a deployment actually returned.

## Reproduce offline

```bash
cost-router experiment run single-call --json
cost-router route-once --synth --task-id t-0002
```

Compare `single_call` and `mix` under `summary.strategies`. `experiments/single-call.yaml` requires
at least 100 tasks, a 100% pass rate for `mix`, at least 20% lower selected cost than premium
and a pass-rate gain of at least **30 percentage points** (`min_escalation_gain: 0.30`).

[Next: if retries help a task pass, what happens to the wait?](08-arena.md)
