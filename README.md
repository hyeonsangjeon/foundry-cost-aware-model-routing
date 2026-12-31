# Foundry Cost-Aware Model Routing

[![ci](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/actions/workflows/ci.yml/badge.svg)](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/actions/workflows/ci.yml)
[![docs](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/actions/workflows/docs.yml/badge.svg)](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/)
[![release-smoke](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/actions/workflows/release-smoke.yml/badge.svg)](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/actions/workflows/release-smoke.yml)
[![python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](pyproject.toml)
[![license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

This project tries the cheapest model first, checks the answer, and calls a stronger
model only when the check fails. You can use it as a drop-in OpenAI-compatible local
proxy (`/v1/chat/completions`). Requests go to Ollama or Apple Silicon MLX on your
machine first, and to a stronger cloud model when the local answer isn't usable. Before
each paid call, the proxy checks that the estimated cost fits your spending limit. It can
save its decisions in a hash-chained cost ledger, so you can recalculate the costs later
from the saved usage and rates, and see whether a record has been edited.

The repo also has the 13 experiments we ran to find out when this saves money and when it
doesn't. Eight of them are simulations on synthetic data (`measured=false`), and the other
five are based on real Azure AI Foundry calls (`measured=true`).

There are four ways to start. If you're new here, begin with the first one:

- After cloning the repo, run `python3 scripts/quickstart.py`. It creates a `.venv`, runs a
  simulation of 100 coding tasks (`measured=false`), checks the result and opens the
  dashboard on a free port. It needs no account, and nothing is sent to Azure or billed.
- The [proxy guide](docs/en/manual/openai-proxy.md)
  ([한국어](docs/ko/manual/openai-proxy.md)) shows how to set up the proxy with Ollama or
  Apple Silicon MLX. In your client you change one setting, `base_url`, to
  `http://127.0.0.1:8787/v1`. Once you've installed the CLI as shown below,
  `cost-router proxy --smoke` tests the whole path without any keys.
- The [Foundry Routing Lab](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/)
  ([한국어](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/)) is the
  project's website. Its first page shows experiment 12, where we sent 24 coding tasks through
  four routes (Cost, Balanced, Quality and direct) three times each. Switch between the
  routes to see which models answered, what they cost and how many tasks passed.
- In the browser you can [play the offline simulation](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/demo/?run=1)
  or [look at the recorded Foundry run](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/demo/?view=measured).
  Neither page sends prompts or makes paid calls.

![Chart of cost and pass rate by route in experiment 12 (measured=true, evidence_tier=directional). The Cost route came to $0.06 and passed 95.8% of the tasks. Direct calls came to $1.34 and passed 100.0%. Cost was 95.2% cheaper over 24 coding tasks at n=3.](docs/assets/03d/cost-vs-quality-scatter.en.svg)

<sub>We ran experiment 12 on Azure AI Foundry on August 6, 2026 (`measured=true`). We sent
24 coding tasks through 4 routes, 3 times each, for 288 planned attempts. The Cost route
(`router-cost`) came to $0.06 and passed 95.8% of the tasks. Calling `gpt-5.6-sol` directly
(`direct-premium`) came to $1.34 and passed 100.0%, which makes Cost 95.2% cheaper. The
4.17 percentage point gap in pass rate is one task, which timed out on all three attempts.
This was one run in one tenant, which is too little for statistical confidence
(`evidence_tier=directional`), and the router's cost depends on which models answered that
day. The full breakdown is in
[Results for 24 tasks on four routes](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/routing-measured-results/).</sub>

![Offline simulation with 100 tasks. The most expensive candidate for every task costs $2.23 in total. The 100 selected answers cost $1.66, and all 254 attempts cost $3.36.](docs/assets/gif/hero.gif)

<sub>These are projected costs for 100 synthetic tasks (`measured=false`), and they come
out the same on every run. The answers the router selected cost $1.66, compared with $2.23
for the most expensive candidate on every task. That is 25.5% lower at a 100% pass rate,
which the CLI prints as `coverage`. Counting every attempt brings the cost to $3.36.
`cost-router experiment run hero` prints the first two totals and the saving, and the
[offline demo](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/demo/?run=1)
also shows the third. The animation is generated by
[`scripts/build_experiment_gifs.py`](scripts/build_experiment_gifs.py).</sub>

Our first live run was
[experiment 09](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/09-live-routing-proof/).
We signed in through Microsoft Entra ID instead of using an API key, and sent five prompts
to one Azure AI Foundry Model Router deployment. Three answers came from `gpt-5.4` and two
from `grok-4-1-fast-reasoning`. The run let us check sign-in, routing, token usage and
latency from end to end, but it was far too small to say anything about savings. On the
same day we also sent those prompts four different ways. Those calls are saved in a
hash-chained ledger that you can replay offline.

The strongest evidence we have comes from
[experiment 12](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/12-router-modes-measured/)
and
[experiment 13](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/13-router-modes-rate-card-gap/),
which we ran on Azure AI Foundry on August 6 and August 14, 2026, again with an Entra
sign-in. Both compare four routes: Model Router in its Cost, Balanced and Quality modes,
and direct calls to `gpt-5.6-sol`. Each run sent the same 24 coding tasks through every route
three times (n=3), for 288 planned attempts. We committed our predictions and the pass/fail
rules before each run's first paid call, and scored the run against them.

The attempts we could price add up to $3.27 in experiment 12 and $4.20 in experiment 13,
each against a $20 cap. The experiment 13 total leaves out 12 replies from a model that
had no rate in our rate card. Both totals are recorded usage multiplied by our rates, and
we haven't checked them against an Azure invoice. They are also slightly too low, because
the client we used for both runs left out the tokens in Grok's answers. Replaying the
saved records of the two runs gave the same totals.

Read these results as directional. Microsoft recommends at least 100 prompts for a
statistically reliable result and treats fewer than 30 as directional only. None of our
measured runs had more than 24, so all of their results are labeled
`evidence_tier = directional`.

## OpenAI-compatible local proxy for Ollama and Apple Silicon MLX

Point any OpenAI-compatible client at `http://127.0.0.1:8787/v1`. The proxy sends the
request to a local model on Ollama or Apple Silicon MLX and checks the reply. It moves on
to a stronger cloud model if the call fails or returns an HTTP error, if the reply is
empty, or if a `json_object` request comes back with invalid JSON. Because it checks the
whole reply first, it doesn't support streaming. Before each paid call it compares the
estimated cost with your spending limit, and returns `HTTP 429 budget_exceeded` if the call
doesn't fit. It can record every decision in a hash-chained cost ledger:

```bash
# Try Ollama or Apple Silicon MLX first, then a cloud model if the local one fails
cost-router proxy --preset ollama-to-frontier --port 8787 --budget-usd 5.00 --ledger proxy-ledger.jsonl
cost-router proxy --preset mlx-to-frontier --port 8787 --budget-usd 5.00

# Test the proxy offline against stand-in local servers, no keys needed (measured=false)
cost-router proxy --smoke

# Check the hash chain and recalculate the costs from the recorded usage
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

In your OpenAI SDK code, only `base_url` changes. Cloud keys stay in the proxy's
environment and never go into client code or YAML:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8787/v1",
    api_key="local-no-key-needed",
)
response = client.chat.completions.create(
    model="auto",
    messages=[{"role": "user", "content": "Summarize this diff in three bullets."}],
)
```

The smoke test (`cost-router proxy --smoke` or `python scripts/smoke_proxy.py`) uses
stand-in servers on your machine and labels every response and ledger record
`measured=false`. Real calls to Ollama, Apple Silicon MLX or a cloud model are recorded as
`measured=true`. The [proxy guide](docs/en/manual/openai-proxy.md)
([한국어](docs/ko/manual/openai-proxy.md)) lists the endpoints, presets, environment
variables and `X-Cost-Router-*` headers.

### Try it offline (no account, no Azure call)

```bash
git clone https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing.git
cd foundry-cost-aware-model-routing
python3.12 -m venv .venv  # or python3.11
source .venv/bin/activate
pip install -e .          # pyyaml is the only core dependency
cost-router hero          # compares cost before and after routing, then checks the result
```

If you'd rather run one command after cloning, `python3 scripts/quickstart.py` sets up the
`.venv` for you, checks the result and opens the dashboard. It prints the port it used,
which may not be 8000. With `--ci` it runs without a browser, checks the PASS result and
the Star link on the page, prints a line that scripts can parse, and shuts the server down.
None of this calls Azure, and the result is labeled `measured=false`.

On our test machine, `cost-router hero --json` took 0.12 s on both supported versions,
CPython 3.11.15 and 3.12.13. A fresh clone and install added roughly 6–9 s. The
[install guide](docs/en/manual/install.md) ([한국어](docs/ko/manual/install.md)) lists the
time for each step and the machine's details.

CI checks the install on 3.11 and 3.12, on Linux runners only. It installs the package with
`pip install .`, not in editable mode, and then runs `cost-router` from a directory outside
the checkout, so a file we forgot to package breaks the build in CI and not on your machine.
The package isn't on PyPI, so you have to install it from a `git clone`.

### Where to go next

- The [proxy guide](docs/en/manual/openai-proxy.md)
  ([한국어](docs/ko/manual/openai-proxy.md)) covers the Ollama and Apple Silicon MLX
  presets, the spending limit (`429 budget_exceeded`), the `X-Cost-Router-*` headers and
  how to verify the ledger.
- [Measurement protocol](docs/en/manual/measurement-protocol.md) explains what may be
  called `measured`, how the sample size limits what a result means, and how saved runs
  are replayed. [How routing works](docs/en/manual/concept.md) follows one task through the
  whole decision.
  (한국어: [측정 절차와 비교 기준](docs/ko/manual/measurement-protocol.md),
  [모델을 고르는 과정](docs/ko/manual/concept.md))
- [Foundry API sample code](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/foundry-samples/)
  ([한국어](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/manual/foundry-samples/))
  shows how to deploy Model Router, call it and build each experiment yourself. The files
  are in [`samples/foundry/`](samples/foundry/README.md).
- [Candidates and settings by task type](docs/en/manual/experiment-atlas.md)
  ([한국어](docs/ko/manual/experiment-atlas.md)) follows one example from its task type to
  the first passing answer.
- [Run your first offline experiment](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/install/)
  ([한국어](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/manual/install/))
  walks through the install. After that,
  [Preview your own prompts](docs/en/manual/customize.md) shows how to bring your own
  tasks.

---

Offline runs work out projected costs from synthetic data and carry
`labels.measured=false`. Only a fresh live call is labeled `measured=true`. We keep the
repo small, with source, tests, placeholder configuration, synthetic samples and the
published records of our paid runs. Private notes and diagrams stay out of Git.

Azure AI Foundry has its own Model Router, and this project works alongside it. Model
Router picks one model per prompt from a single deployment, and it can use OpenAI, Grok,
DeepSeek, Llama and gpt-oss models without separate deployments (Claude is the only
exception). This repo takes over after that pick. It accepts the answer only if the checks
pass and otherwise moves to a stronger model, and it applies the spending limit before it
calls more than one. It can save each decision in a hash-chained ledger, so the costs can be
recalculated later. You can also put a Model Router deployment into a comparison as one of
the routes.

## Requirements

- Python 3.11 or 3.12. Version 3.10 can't import the router, because it has no `StrEnum`.
  We don't run newer versions in CI, and `pip` refuses to install on them. Check yours
  first with `python3 --version`.
- `git`, plus network access for a one-time install. The only core dependency is `pyyaml`.

## The offline example in more detail

`cost-router hero` runs the default experiment, which compares cost with pass rate on
synthetic data. It's a projection that comes out the same every time, and nothing in it is
measured (`labels.measured=false`). It prints the cost before and after routing and one
example task, then checks the result against the limits in the experiment file. If the
result falls below them, it exits with an error. In the output and in every `expect`
field, `coverage` means the offline pass rate, which is the number of tasks a model passed
divided by the number of tasks counted.

```bash
cost-router hero
cost-router hero --serve --port 8000   # starts the dashboard, on another port if 8000 is busy
```

## Run it on your own Foundry deployments

> **Status: in progress.** The steps below work with an existing Foundry deployment, but
> we don't have a release check that runs them from start to finish, so we can't promise
> how long they take. The offline example above does have one.

The example above uses synthetic data. If you want to see the Foundry API calls themselves,
start with the [sample code](samples/foundry/README.md). Each file shows one step, such as
creating the Model Router deployments, sending a request, trying models in order or working
out the cost. The samples run for free against a small stand-in server on your machine, and
`--live` points them at your Azure resource:

```bash
pip install -e '.[foundry]'
python samples/foundry/first_call.py          # free, answered by the stand-in server
python samples/foundry/first_call.py --live   # one billed request to your deployment
```

To route requests to the Azure AI Foundry models you've deployed, register them in a fleet
config and choose which one plays each role (router, cheapest, premium and ensemble). Then
run the live four-way comparison. It makes real, billable calls, uses the token counts they
return, and labels the result `measured=true`:

```bash
cost-router models list        # the models in the fleet config and the role each one has
cost-router models select --premium gpt-5.4 --ensemble gpt-5.4-nano,gpt-5.4-mini,gpt-5.4
cost-router foundry arena --fleet .foundry-fleet.local.yaml --live
```

`python3 scripts/quickstart.py --foundry` installs the `.[foundry]` extra and prints the
next steps in order. It makes no Azure call itself and leaves `doctor` and a paid smoke
test (three short prompts) for you to run when you're ready.

[Register and select your models](#register-and-select-your-models) below covers the
config format, the terminal `/model` picker, choosing models in the dashboard, and a smoke
test for a single deployment.

You can also start a paid run from the browser. `cost-router dashboard --live` serves the
same dashboard on `127.0.0.1` with a session token. It gets your Entra sign-in from
`az login`, and no credential passes through the browser:

```bash
az login                      # Entra sign-in; the page has no credential field
cost-router dashboard --live  # prints a 127.0.0.1 URL with a random port and a session token
```

A paid run needs a run plan, so add `--config .foundry.local.yaml` to the second command.
Without a plan you can look around, but the server refuses to start the run. The page checks
the connection and shows the prompts with an estimated cost. Nothing is billed until you
approve and run. You then see the progress, and when the run ends the page replays the saved
record to verify it. The setup, from `.env` to approval, is in
[Preview your own prompts](docs/en/manual/customize.md) and
[Prepare Foundry access](docs/en/manual/foundry-setup.md) (한국어:
[내 프롬프트 미리 확인하기](docs/ko/manual/customize.md),
[Foundry 접근 준비하기](docs/ko/manual/foundry-setup.md)).

If you saved a four-way comparison to a ledger from the terminal, you can recalculate its
costs with `cost-router ledger measured-replay`. The public demo linked at the top of this
page only replays a finished run and can't make paid calls.

## The 13 experiments

We wrote up 13 experiments on when routing by cost saves money and when it doesn't. Six of
them are YAML files you can run with one command (`cost-router experiment run <name>`). The
rest use other commands, such as `policy regression`, `foundry arena` and the ones for
measured runs.

Experiments 01–08 are offline projections over synthetic data (`labels.measured=false`).
Their router cost counts only the selected answers and leaves out the other attempts.
Experiments 09–13 are based on real Foundry runs (`evidence_tier = directional`).
Experiment 10 made no new calls and checked a run we had saved on the same day as 09. The
three paid comparisons, 11 to 13, have their own table further down.

| # | Experiment | What we tried | Result |
| --- | --- | --- | --- |
| 01 | [Trying the cheapest model first](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/01-hero/) | Route 100 synthetic coding tasks, cheapest candidate first | 100% pass rate at 25.5% lower cost |
| 02 | [Following five routing decisions](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/02-curated/) | Route five tasks that are easy to follow by eye | 100% pass rate at 56.7% lower cost |
| 03 | [Dropping the two most expensive models](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/03-coverage-cliff/) | Remove the two most expensive models to save more | Cost falls, but the pass rate drops from 100% to 67% |
| 04 | [Routing six hard tasks](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/04-no-free-lunch/) | Route tasks that only the most expensive candidate passes | 100% pass rate, 0% saved |
| 05 | [Calling every candidate](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/05-ensemble-fanout/) | Call every candidate for six tasks and keep one answer each | 100% pass rate. The selected answers cost 47% less than always using the most expensive candidate, but all the calls together cost 3.74 times as much as the selected answers |
| 06 | [Stopping at the first pass](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/06-fanout-dial/) | Try the candidates one by one on the same six tasks | Same six choices as 05 in 13 attempts instead of 20. Counting every attempt, the cost fell from $0.50 to $0.19 |
| 07 | [Picking once versus checking first](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/07-model-router/) | Pick a model up front, or check the answers before choosing | On 100 synthetic tasks, picking once passed 52% and checking first passed 100%. This isn't a product measurement |
| 08 | [Comparing cost and wait time](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/08-arena/) | Handle one patch in four ways and compare cost and wait | Trying candidates in order gives the cheapest passing answer and the longest wait. Both cost and latency are projections |
| 09 | [Sending five requests to Model Router](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/09-live-routing-proof/) *(measured)* | Send five prompts to a real Foundry Model Router deployment | One `model-router` deployment sent 3 requests to `gpt-5.4` and 2 to `grok-4-1-fast-reasoning`. This was the repo's first `measured = true` run, with an Entra sign-in and no API key |
| 10 | [Verifying the saved calls](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/10-measured-ledger/) *(measured)* | Check a saved run of the same five prompts, sent four ways on the day of 09 | All five records in the hash-chained ledger are intact. `measured-replay` recalculates the cost of each call from its saved token usage and rates, and fails if a record was edited. The router's costs in it are incomplete, and a versioned note makes every report say so. Offline runs have their own ledger |

Experiments 11, 12 and 13 are three paid runs of the same comparison. Each of them sent the 24
coding tasks in [`benchmarks/original-coding/`](benchmarks/original-coding/README.md)
through Model Router's Cost, Balanced and Quality modes and directly to `gpt-5.6-sol`,
three times per route (n=3).

| # | Run | Outcome |
| --- | --- | --- |
| 11 | [Comparing four routes for the first time](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/11-router-modes-void/) *(measured)* | Void, but we keep it published. Only 79.2% (57/72) of the Quality attempts could be graded, below the 90% floor. Separately, 43.4% of all attempts couldn't be priced, which left two routes with incomplete costs. Either problem was enough to void the run |
| 12 | [Comparing cost and pass rate on four routes](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/12-router-modes-measured/) *(measured)* | This run is publishable. It passed every check we had set, and the costs came out as `cost < balanced < premium < quality`. The 95.2% saving published on the site comes from here |
| 13 | [Running the comparison again with a longer timeout](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/13-router-modes-rate-card-gap/) *(measured)* | We raised the read timeout, and timeouts fell from 11 to 1. The models that answered changed too. Twelve Balanced replies came from `gpt-5.6-terra`, which wasn't in our rate card, so we make no cost claim for Balanced |

Routing costs less in experiments 01 and 02. Experiments 03–07 test how that can fail or end
up costing more, and 08 compares four approaches on one task with illustrative latency.
Experiments 09–13 document the paid requests and how we verified them.

Each YAML file has an `expect` block, and CI fails if a result drifts outside its limits.
One limit rejects a saving that is implausibly large, and another sets how far the router's
pass rate has to stay above that of picking once. For the paid comparisons we committed the
pass/fail rules before each run. A run that fails them is published as void instead of
being dropped, as experiment 11 was.

[All 13 experiments](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/)
([전체 실험 13개](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/lab-notebook/))
lets you filter the notes, and
[Running the same comparison three times](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/lab-notebook/story-arc/)
([한국어](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/lab-notebook/story-arc/))
explains what changed between experiments 11, 12 and 13.

## Adding a deployment

The repo works with Foundry deployments you already have and creates none of its own. To add
one to the four-way comparison, list its deployment name in a fleet YAML file
(`samples/fleet/*.yaml`) and give it a role. Model Router needs no extra deployments,
because a single `model-router` deployment already routes across providers (OpenAI, xAI,
DeepSeek and Meta). The repo leaves the choice among them to the router. It checks the
answer that comes back, tries another model after a failure, limits spending and records
the decision.

## Usage

Install the dev tools (ruff and pytest) if you want to run the test suite:

```bash
make dev            # or: pip install -e ".[dev]"
```

Replay the routing decisions on the sample tasks and compare the cost with the baseline:

```bash
cost-router replay              # five sample tasks with saved check results
cost-router replay --synth      # the whole workload with generated check results
cost-router route-once --task-id t-0003
cost-router evals --synth       # compared with the most expensive candidate on every task
```

### Named experiments

A named experiment is a small YAML file (`experiments/*.yaml`). It fixes the workload, its
offline check results, the rates and the policy, and an `expect` block sets the limits the
result has to stay within. The files are in [`experiments/`](experiments/), and
[Test a routing rule with YAML](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/manual/experiments/)
([한국어](https://hyeonsangjeon.github.io/foundry-cost-aware-model-routing/ko/manual/experiments/))
describes the settings.

```bash
cost-router experiment list          # list available experiments
cost-router experiment run curated   # run one by name
cost-router experiment run hero --json
```

In experiment 04 only the most expensive candidate passes each of six hard tasks. Routing keeps
the full pass rate there but saves 0%, and CI fails if a change ever reports a saving
([04 Routing six hard tasks](docs/en/lab-notebook/04-no-free-lunch.md)):

```bash
cost-router experiment run limits    # coverage 100.0% · saved 0.0%
```

Removing the expensive models from the policy looks cheaper, but the pass rate drops from
100% to 67%
([03 Dropping the two most expensive models](docs/en/lab-notebook/03-coverage-cliff.md)):

```bash
cost-router policy regression --candidate experiments/policies/cost-cut.yaml --synth
```

On high-value tasks the router calls every candidate (compare mode), but the projected cost
counts only the answer it selected. `src/router/metrics.py` also adds up all the candidate
calls and records the difference for the dashboard and its run history
([05 Calling every candidate](docs/en/lab-notebook/05-ensemble-fanout.md)):

```bash
cost-router experiment run ensemble          # 100% coverage, −47%, but all calls cost 3.74× the selected ones
cost-router metrics emit ensemble            # Azure Monitor / OTel metric records (offline, measured=false)
cost-router experiment run ensemble --metrics-store runs.jsonl
cost-router metrics history --store runs.jsonl
```

Experiment 06 takes the six tasks from 05 and raises `compare_min_value` from 0.75 to 1.10,
which turns off the parallel comparisons. The pass rate (100%) and the selected cost
($0.13) stay the same. The extra cost of comparing all candidates falls from $0.36 to zero,
although the seven failed attempts made in sequence cost about $0.05. The experiment fails
if the parallel cost ratio goes above its `max_tax_ratio` ceiling
([06 Stopping at the first pass](docs/en/lab-notebook/06-fanout-dial.md)):

```bash
cost-router experiment run adaptive          # six passes in 13 attempts
```

In experiment 09, a Foundry Model Router deployment selected one model for each request.
The reply named the model but not the rule behind the choice. The ordered approach in this
repo works differently, because it can try another candidate after a failed check.

Experiment 07 adds a generic approach that picks one model per task and stops there. It
runs on synthetic tasks (`measured=false`) and doesn't measure a product. Picking once
reaches a 52% pass rate, while the default policy reaches 100% by trying candidates in
order on 74 tasks and comparing all of them on 26. The `min_escalation_gain` setting checks
that the gap, 48 percentage points here, clears a 30-point minimum
([07 Picking once versus checking first](docs/en/lab-notebook/07-model-router.md)):

```bash
cost-router experiment run single-call       # 100% coverage, −25.5%, escalation gain +48.0 percentage points
```

`cost-router foundry live` calculates the cost of a Model Router run from the token usage
the endpoint reported. By default it replays a saved run, which works offline and gives the
same output every time. It calls Azure only when you add `--live`, and only that result is
labeled `measured=true`.

For the saved run it prints `$0.02` (avg `$0.0041`/task), and that amount is incomplete.
Model Router is billed in two parts, a markup on the router's input tokens and the charges
of the model that answered. The rate card used here has no rate for the markup, which leaves
one part out of every routed amount. The CLI marks these amounts with `†` and refuses to
publish a saving for the router. It shows no pass rate at all, because the answers weren't
graded. Direct calls don't pay the markup, and their amounts aren't affected.

A versioned note
([`samples/annotations/legacy-router-pricing.annotation.json`](samples/annotations/legacy-router-pricing.annotation.json))
records what is missing. If the note is gone, or its hashes don't match the saved files, the
reports withhold the router cost and the ledger replay fails. `foundry status` masks secrets
in its output. The manual page for these commands is
[Read a saved Model Router response](docs/en/manual/foundry-live.md)
([한국어](docs/ko/manual/foundry-live.md)):

```bash
cost-router foundry status                   # masked config, and whether live calls are set up
cost-router foundry live                      # replays the saved run (offline, measured=false)
cost-router foundry live --store runs.jsonl   # also saves the summary to runs.jsonl
cost-router foundry live --live --workload my-prompts.jsonl \
  --pricing samples/pricing/your-tenant.yaml  # real Azure calls (measured=true)
```

### Cost before and after routing

`make replay-all` and `cost-router replay --synth` end by comparing two costs. The first is
the premium baseline, which uses the most expensive candidate for every task and is labeled
`naive` in the output. The second is cost-aware routing, which keeps the cheapest candidate
that passes its checks and moves to a stronger one only after a failure. On the full
synthetic workload of 100 tasks:

```bash
cost-router replay --workload samples/telemetry/mixed-coding-workload.sample.jsonl --synth
```

```text
before / after  (offline projection over synthetic data; labels.measured=false)
  BEFORE  naive: most expensive candidate per task   $2.23
  AFTER   cost-aware routing                         $1.66
  SAVED   $0.57  (25.5% lower)  at 100.0% coverage
  strategy  single-route=74 ensemble=26  |  clean-first=19 compared=18 escalated=55 tie-broken=8
```

These costs are projected from synthetic data, and every trace carries
`labels.measured=false`. What you would save depends on your own tasks and rates. All model
names are placeholders.

The same commands are available through `make`, or as `python -m router`:

```bash
make replay        make replay-all      # full workload (deterministic synth signals)
make evals         make evals-all
make check         make test            # validation gate / pytest
```

With `--synth`, the check results are generated from each task's class and difficulty and
from the policy's assumed pass rates. The full workload therefore replays the same way every
time.

## Audit ledger and single-call baselines

You can save every decision from a replay, or from a single task, to an append-only JSONL
ledger. `cost-router` can then make the decisions again from the saved inputs and check that
the results match:

```bash
cost-router replay --synth --ledger reports/routing.local.jsonl
cost-router ledger replay --ledger reports/routing.local.jsonl
```

Each record holds hashes of the policy and the rates, the task's risk and difficulty, and
the candidates in order with their check results. It also has the budget decision, the
chosen model and its cost, and a label that marks the run as offline. Verification passes
only if every decision comes out byte for byte the same and at least 99% of the required
fields are present.

In an offline replay the router reads check results that were prepared in advance, so
looking at a candidate isn't a model call. The ledger counts only the selected answer's cost
and says so with the billing basis `selected-execution-only`. A live version that called
several models would have to count each of those calls, and any calls that judge the answers,
separately.

The replay and eval summaries also include three simple baselines that make one call per
task. `cost` picks the cheapest candidate in each task class, `balanced` the middle one and
`quality` the most expensive one. They are fixed placeholder rules for comparison and say
nothing about how a managed router works inside.

## Register and select your models

The live four-way comparison (`cost-router foundry arena`) and the dashboard read a fleet
config. This is a small YAML file where you list your deployed Azure AI Foundry models and
give them roles. There are four roles: the router (labeled main), the cheapest model, the
premium model, and the ensemble, which is a group of models called in parallel. Each role
becomes one arm of the comparison, meaning one strategy that runs on the same tasks. The
file is yours to edit and looks like this:

```yaml
# samples/fleet/foundry-5series.fleet.yaml
models:
  - { name: gpt-5.4-nano, deployment: gpt-5.4-nano, tier: small }
  - { name: gpt-5.4,      deployment: gpt-5.4,      tier: frontier }
  - { name: model-router, deployment: model-router, tier: router }
roles:
  router: model-router
  cheapest: gpt-5.4-nano
  premium: gpt-5.4
  ensemble: [gpt-5.4-nano, gpt-5.4-mini, gpt-5.4]
```

`name` is what the roles refer to, and `deployment` is the Azure deployment the live client
calls. The two can differ. The cost is looked up under the model named in the reply. Use
your own file by passing `--fleet PATH` or setting `FOUNDRY_FLEET_PATH`. Without either, the
bundled sample is used, and if that is missing, a default built into the code.

In the terminal you can list the models and then pick one for each role, either in the
interactive `/model` picker or with flags. The choice is saved to
`.foundry-fleet.local.yaml`, which Git ignores:

```bash
cost-router models list          # models, roles, and whether live calls are set up
cost-router models select        # interactive: enter a number or name for each role
cost-router models select --premium gpt-5.4 --ensemble gpt-5.4-nano,gpt-5.4-mini,gpt-5.4
cost-router foundry arena --fleet .foundry-fleet.local.yaml --live   # measure your own models
```

The dashboard also has a panel for assigning models to roles, with dropdowns for router,
cheapest and premium and checkboxes for the ensemble. Whatever you pick, its button replays
the same saved Foundry run, labeled `measured = false` and `provenance = recorded`. It also
shows the terminal command that would measure your selection live. This panel never makes
paid calls.

If you have only one deployment, copy `samples/fleet/single-deployment.example.yaml` and
point every role at your model. That is enough to test the whole live path: the Entra
sign-in, a real call, its token usage, the calculated cost and the hash-chained ledger.
Since every role then calls the same model, the results can't be used to compare models.

## HTTP service

The same routing code also runs as a small offline HTTP service. It is built on the Python
standard library, uses no web framework and never calls a model provider:

```bash
cost-router serve --host 127.0.0.1 --port 8000   # or: make serve
```

If the port is already in use, the server moves to the next free one and prints the URL.

These endpoints return JSON, need no network and give the same answer for the same request:

| Method | Path           | Purpose                                                  |
| ------ | -------------- | -------------------------------------------------------- |
| GET    | `/healthz`     | Check that the server is running.                        |
| GET    | `/policy`      | Policy version and the ordered candidates for each task class. |
| GET    | `/fleet`       | The models, their current roles, and whether live calls are set up. |
| POST   | `/fleet/run`   | Validate a role assignment and replay the recorded four-way comparison. |
| POST   | `/route`       | Route one task and return its trace.                     |
| POST   | `/batch-route` | Route several tasks and return their traces and a summary. |

This request routes a single task. It comes without check results, so the server generates
them:

```bash
curl -s http://127.0.0.1:8000/route \
  -H 'content-type: application/json' \
  -d '{"task": {"task_id": "t-0001", "class": "generate",
                "tokens": {"input": 1232, "cached": 448, "output": 418, "reasoning": 168}},
       "synth": true}'
```

`pricing` accepts `"illustrative"`, the default, which uses the bundled sample rates, or
`"none"`, which leaves out cost estimates. To use your own check results, send `signals` for
each model. `/batch-route` takes a `tasks` array. Its summary has the pass rate, the total
cost and counts by mode and reason, but not the baseline comparison that `cost-router evals`
prints.

### Container

The container image runs the offline service. It can be made public, because its build
context has no secrets or local notes:

```bash
make docker-build          # docker build -t cost-router:local .
make docker-run            # serves on http://127.0.0.1:8000
```

## Policy commands and regression checks

These commands show, validate, compare and simulate routing policies. Run the last one
before you change a policy, to see what happens to cost and pass rate:

```bash
cost-router policy show
cost-router policy validate --policy src/policy/seed_policy.yaml
cost-router policy diff --candidate samples/policy/candidate.example.yaml
cost-router policy simulate --policy samples/policy/candidate.example.yaml --synth
cost-router policy regression --candidate samples/policy/candidate.example.yaml --synth
```

`replay`, `route-once`, `evals` and `serve` all accept an optional `--policy PATH`. If you
leave out `--policy`, they use the file named in the `COST_ROUTER_POLICY` environment
variable, and otherwise the bundled policy. The service loads its policy at startup, and a
request can't choose a different file.

The regression report scores the base policy and the candidate policy on the same check
results, so any difference comes from the routing change. With `--synth`, the results are
generated once for all the models in either policy. A model that appears in both keeps the
base policy's `prior_pass`, and the most expensive one for each task type is guaranteed to pass. Raising
`prior_pass` in the candidate policy therefore changes nothing, while removing an expensive
model shows how much of the pass rate goes with it.

The bundled candidate policy removes `premium-max` from `repo_patch`. On the 100 synthetic
tasks it costs `$1.34`, compared with `$1.66` for the base policy, but its pass rate drops
from `100%` to `93%`. The report shows both changes. The result is the same on every run, and
the model names are placeholders.

---

If you used this in a customer meeting or a workshop, or reproduced it on your own tenant,
please
[file a field-use report](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/issues/new?template=field-use.md),
especially if it didn't fit. Clone counts can't tell a person from a CI job, so a two-line
note about where you used it tells us more than the metrics do.
