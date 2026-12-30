---
hide: [navigation, toc]
---

<div class="lab-home" markdown>
<div class="lab-lead" markdown>
<div class="lab-pitch" markdown>

<div class="lab-kicker"><span class="lab-measured">Azure AI Foundry</span> / Experiment 12</div>

# One deployment.<br>**Three models.** {#foundry-cost-aware-model-routing}

We sent 24 coding tasks three times per route. **Balanced** picked one Grok or GPT model
per request. Switch routes to see who answered and what it cost.

[Experiment board :material-arrow-right:](lab-notebook/index.md){ .md-button .md-button--primary }
[:material-play-outline: Offline demo](/foundry-cost-aware-model-routing/demo/?run=1){ .md-button }

<small>Free demo. No install, sign-in or model calls.</small>

</div>
<div class="lab-instrument" markdown>

<!-- route-picker -->

<div class="lab-source" markdown="span">One measured run, not a forecast. [Compare all four routes :material-arrow-right:](manual/routing-measured-results.md)</div>

</div>
</div>

<div class="lab-example" markdown>
<div markdown>

<div class="lab-kicker">Offline simulation / Experiment 02</div>

## What if the first answer fails?

For a test-writing task, we tried the next candidate **only after a failed check**.
These are sample names and simulated checks, not the models Foundry called.

[Follow the decision :material-arrow-right:](manual/concept.md)

</div>
<div class="lab-trace" markdown>

**Write tests for `merge_intervals`** <small>t-0006</small>

1. `mini-fast` *Tests failed*
2. `swift-coder` *Tests failed*
3. `balanced-pro` **Accepted**

</div>
</div>

<div class="lab-reading" markdown>

-   :material-notebook-outline: **Lab notes**

    [Why we ran the same 24 tasks three times](lab-notebook/story-arc.md)

    A timeout fix exposed a missing price.

-   :material-console: **Get started**

    [Replay the sample on your machine](manual/install.md)

    Inspect five decisions, then try 100 tasks.

-   :material-source-branch: **Apply it**

    [Try a local model before the cloud](manual/openai-proxy.md)

    Connect Ollama or MLX to an OpenAI client.

</div>

??? question "Can I measure my own Foundry deployment?"

    Yes, from your machine, not this site. [Set up Foundry](manual/foundry-setup.md)
    and [review the run](manual/run-plan.md) before approving paid calls.
    The [local dashboard](manual/dashboard.md) saves the record in `results/cockpit/<run-id>`.

</div>
