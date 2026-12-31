---
hide: [navigation, toc]
---

<div class="lab-home" markdown>
<div class="lab-lead" markdown>
<div class="lab-pitch" markdown>

<div class="lab-kicker"><span class="lab-measured">Azure AI Foundry</span> / Experiment 12</div>

# Using three models<br>**with one deployment** {#foundry-cost-aware-model-routing}

Model Router picks one model for each request. In experiment 12 we sent 24 coding tasks
through four routes, three times each. On the Balanced route, one deployment used Grok,
GPT-5.4 and GPT-5.5. Switch routes to compare the models and what they cost.

[Experiment board :material-arrow-right:](lab-notebook/index.md){ .md-button .md-button--primary }
[:material-play-outline: Offline demo](/foundry-cost-aware-model-routing/demo/?run=1){ .md-button }

<small>The demo is free, needs no install or sign-in and calls no models.</small>

</div>
<div class="lab-instrument" markdown>

<!-- route-picker -->

<div class="lab-source" markdown="span">From one run in one environment. [Compare all four routes :material-arrow-right:](manual/routing-measured-results.md)</div>

</div>
</div>

<div class="lab-example lab-code" markdown>
<div markdown>

<div class="lab-kicker">Sample code</div>

## Calling Model Router with the Foundry API {#calling-it-from-the-foundry-api}

Send a request with the deployment name. Model Router picks one model, and the reply names the
model that answered. Other samples send one prompt to three models or work out what a reply cost.

[See all the sample code :material-arrow-right:](manual/foundry-samples.md)

</div>

```python
response = client.chat.completions.create(
    model="model-router",  # the deployment name
    messages=[{"role": "user", "content": prompt}],
    max_completion_tokens=8192,
)

print(response.model)  # grok-4-1-fast-reasoning
print(response.usage)  # the token counts behind the cost
```

</div>

<div class="lab-example" markdown>
<div markdown>

<div class="lab-kicker">Offline simulation / Experiment 02</div>

## Trying the next model until one passes {#when-the-first-answer-fails-a-check}

This task asks for unit tests. The next candidate gets a turn only when the previous
answer fails a check. The model names and check results are sample data.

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

    [Running the same comparison three times](lab-notebook/story-arc.md)

    We changed the rate card, the output limit and the timeout between runs.

-   :material-console: **Get started**

    [Run the sample on your machine](manual/install.md)

    Install the CLI and run 100 sample tasks.

-   :material-source-branch: **Apply it**

    [Try a local model before the cloud](manual/openai-proxy.md)

    Connect Ollama or MLX to an OpenAI client.

</div>

??? info "Measuring your own Foundry deployment"

    You run the measurement on your own machine. This site only shows saved results.
    [Set up Foundry](manual/foundry-setup.md), [review the run plan and budget](manual/run-plan.md),
    then approve the paid calls. The [local dashboard](manual/dashboard.md) saves each run
    in `results/cockpit/<run-id>`.

</div>
