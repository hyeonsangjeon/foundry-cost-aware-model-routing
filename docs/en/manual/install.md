# Run your first offline experiment

Compare two ways to handle 100 sample tasks: always pick the most expensive model for the task, or let the router choose. [Watch the simulation now](/foundry-cost-aware-model-routing/demo/?run=1) or reproduce it in your terminal below. Neither option calls a model.

To send real prompts instead, [connect a local model](openai-proxy.md) or [prepare Azure Foundry](foundry-setup.md) for a paid run.

## Install the CLI

Use a Linux or macOS shell (WSL on Windows), Git and **Python 3.11 or 3.12**. Downloading the repository and packages needs a connection. The experiment itself needs no network, API key or model download.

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

    For Python 3.11, use `python3.11` in the first line.

=== "uv"

    ```bash
    uv venv --python 3.12 .venv
    . .venv/bin/activate
    uv pip install -e .
    ```

## Run the sample

Stay in the repository root with the environment active.

```bash
cost-router --version
cost-router hero
```

Look for these lines near the end:

```text
reproducibility  PASS
  PASS  coverage: 100.0% ≥ 100.0%
  PASS  savings: 25.5% ≥ 20.0%
  PASS  tasks: 100 ≥ 100
```

All 100 tasks passed the simulated checks. The projected cost fell from **$2.23 to $1.66**. This comparison prices the selected model for each task, not every attempt. `measured=false` means these are estimates, not Azure charges.

On `t-0078`, the first candidate, `mini-fast`, passed every check (`clean-first`). The most expensive candidate was `deep-reasoner`. Both names stand for simulated models. Inspect that decision:

```bash
cost-router route-once --task-id t-0078 --synth
```

**Next:** [Trace a failed check and a second attempt](cli.md), or [change the experiment's pass criteria](experiments.md).

??? question "Command not found, install refused or check failed?"
    In a new terminal, return to the repository and repeat the activation line above. Check `python --version`: the package accepts only 3.11 and 3.12. `python -m router hero` also runs the installed CLI.

    `FAIL` and a nonzero exit code mean a threshold was missed. Check the inputs in `experiments/hero.yaml` and inspect `cost-router hero --json` before changing a threshold.

??? example "More sample runs and developer checks"
    `cost-router experiment list` shows the available examples. `cost-router replay` prints five decisions; `cost-router replay --synth` prints all 100.

    With Make, use `make replay` or `make replay-all` for the decisions and `make evals` or `make evals-all` for totals. Install developer tools with `python -m pip install -e ".[dev]"` or `make dev`, then use `make test`, `make lint` or `make check`.

??? info "How long did installation take?"
    These are observations on one Linux machine, not a time guarantee. The subsecond result covers only the command **after** installation.

    | Step | CPython 3.11.15 | CPython 3.12.13 |
    | --- | ---: | ---: |
    | `git clone --depth 1` | 1.17 s | 1.37 s |
    | Create environment and install without pip cache | 7.18 s | 4.83 s |
    | Create environment and install with pip cache | 6.59 s | 4.60 s |
    | `cost-router hero --json` | 0.12 s | 0.12 s |

    The last row is the median of three runs (minimum 0.12 s, first run 0.18 s). The host reported Ubuntu 22.04.5 LTS, x86_64, 8 vCPUs and `Linux-3.10.102-x86_64-with-glibc2.35`; the kernel and distribution reports were not independently verified. Both Python builds came from uv. The uncached install used `pip install --no-cache-dir`.
