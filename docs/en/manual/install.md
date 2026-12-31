# Run your first offline experiment

This experiment runs 100 sample tasks in two ways. One always uses the most expensive model for the task, and the other lets the router choose. You can [watch the simulation in your browser](/foundry-cost-aware-model-routing/demo/?run=1), or run it in your terminal with the steps below. Neither one calls a model.

To send real prompts, [connect a local model](openai-proxy.md), or [set up Azure Foundry](foundry-setup.md) for a paid run.

## Install the CLI

You need Git, **Python 3.11 or 3.12** and a Linux or macOS shell (WSL on Windows). Downloading the repository and its packages needs an internet connection. After that, the experiment runs without a network, an API key or a model download.

```bash
git clone https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing
cd foundry-cost-aware-model-routing
```

=== "pip"

    ```bash
    python3.12 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e .
    ```

    If you have Python 3.11, start the first line with `python3.11`.

=== "uv"

    ```bash
    uv venv --python 3.12 .venv
    . .venv/bin/activate
    uv pip install -e .
    ```

## Run the sample

Run these in the repository root while the environment is active:

```bash
cost-router --version
cost-router hero
```

Near the end of the output you should see these lines:

```text
reproducibility  PASS
  PASS  coverage: 100.0% ≥ 100.0%
  PASS  savings: 25.5% ≥ 20.0%
  PASS  tasks: 100 ≥ 100
```

All 100 tasks pass the simulated checks. The projected cost, printed a few lines higher, is $2.23 with the most expensive candidate on every task and $1.66 with the router. Both totals count only the model selected for each task and leave out the other attempts. The output is labeled `measured=false` because these are estimates and not Azure charges.

The output also highlights one task, `t-0078`. Its first candidate, `mini-fast`, passes every check, so the router stops there and gives the reason as `clean-first`. The most expensive candidate for the same task is `deep-reasoner`. Both names stand for simulated models. This command prints the whole decision as JSON:

```bash
cost-router route-once --task-id t-0078 --synth
```

From here you can [follow a task that needs a second attempt](cli.md) or [change what the experiment has to pass](experiments.md).

??? question "If a command isn't found, the install is refused or a check fails"
    A new terminal starts without the environment, so go back to the repository and run the activation line above again. If the install is refused, check `python --version`. The package accepts only 3.11 and 3.12. You can also start the installed CLI with `python -m router hero`.

    `FAIL` and a nonzero exit code mean that the run missed a threshold. Before you change the threshold, check the inputs in `experiments/hero.yaml` and look at the output of `cost-router hero --json`.

??? example "More sample runs and developer checks"
    `cost-router experiment list` shows the available examples. `cost-router replay` prints the decisions for five tasks, and `cost-router replay --synth` prints them for all 100.

    If you use Make, `make replay` and `make replay-all` print the decisions, and `make evals` and `make evals-all` print the totals. To work on the code, install the developer tools with `python -m pip install -e ".[dev]"` or `make dev`. You can then run `make test`, `make lint` and `make check`.

??? info "Install times on one Linux machine"
    We timed these steps on a single machine, so yours may take longer or shorter.

    | Step | CPython 3.11.15 | CPython 3.12.13 |
    | --- | ---: | ---: |
    | `git clone --depth 1` | 1.17 s | 1.37 s |
    | Create environment and install without pip cache | 7.18 s | 4.83 s |
    | Create environment and install with pip cache | 6.59 s | 4.60 s |
    | `cost-router hero --json` | 0.12 s | 0.12 s |

    The last row times the command alone, after the install, and is the median of three runs. The fastest took 0.12 s and the first took 0.18 s. The machine reported Ubuntu 22.04.5 LTS, x86_64, 8 vCPUs and `Linux-3.10.102-x86_64-with-glibc2.35`. We didn't verify the kernel or the distribution separately. Both Python builds came from uv, and the install without a cache used `pip install --no-cache-dir`.

## Building it with the Foundry API {#foundry-api}

`cost-router hero` only does calculations, while the sample `first_call.py` sends a request through the API. It gives one coding task to a Model Router deployment and prints which model answered.

```python title="samples/foundry/first_call.py"
--8<-- "samples/foundry/first_call.py:call"
```

Keep the environment you created above active, add the Foundry packages and run the sample. Unless you pass `--live`, a small stand-in server on your own machine replies, so the run costs nothing and you don't need an Azure account.

=== "pip"

    ```bash
    python -m pip install -e '.[foundry]'
    ```

=== "uv"

    ```bash
    uv pip install -e '.[foundry]'
    ```

```bash
python samples/foundry/first_call.py          # free, on the stand-in server
python samples/foundry/first_call.py --live   # calls your Azure deployment (billed)
```

```text
Offline replies. Nothing is sent to Azure (measured=false).

requested: model-router
answered:  grok-4-1-fast-reasoning
tokens:    {'input': 166, 'cached': 0, 'output': 52, 'reasoning': 640}
```

The model name and token counts are examples from the stand-in server. Before you use `--live`, follow the setup steps in [Foundry API sample code](foundry-samples.md#live). You can read all of [`first_call.py`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/first_call.py) on GitHub.
