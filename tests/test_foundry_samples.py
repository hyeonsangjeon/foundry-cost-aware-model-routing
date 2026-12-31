"""The Foundry samples run as published and send the same requests as the experiments.

Everything here talks to samples/foundry/offline_server.py on this machine. The samples
are only useful if they match the code that produced the measured runs, so the request,
the token counts, the cost and the retry rules are compared with ``src/router``. The pages
that show them are checked too: every command without ``--live`` has to run.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("openai")

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples" / "foundry"
sys.path.insert(0, str(SAMPLES))

import choose_approach  # noqa: E402
import compare_routes  # noqa: E402
import foundry_client  # noqa: E402
import offline_server  # noqa: E402
import try_in_order  # noqa: E402
from openai.types import CompletionUsage  # noqa: E402

from router.budget import BudgetGate  # noqa: E402
from router.foundry_live import (  # noqa: E402
    AzureModelRouterClient,
    FoundryConfig,
    _usage_from_response,
)

LIBRARIES = {"foundry_client.py", "offline_server.py"}
SHOWN = sorted(
    p.name for p in SAMPLES.iterdir()
    if p.is_file() and p.name not in {"README.md", "offline_server.py"}
)
PAGES = sorted((ROOT / "docs").glob("*/**/*.md"))
COMMAND = re.compile(r"^ *python3? samples/foundry/([\w.]+\.py)([^#\n]*)", re.M)
COMMANDS = sorted({path.name for path in SAMPLES.glob("*.py")} - LIBRARIES | {
    f"{name} {options.strip()}".strip()
    for path in [*PAGES, ROOT / "README.md", *SAMPLES.glob("*.py"), SAMPLES / "README.md"]
    for name, options in COMMAND.findall(re.sub(r"\\+\n *", "", path.read_text("utf-8")))
    # `--out` writes a file and `--verify` reads it. The record_calls.py tests cover both.
    if not {"--live", "--out", "--verify"} & set(options.split()) and name not in LIBRARIES
})


def run(command: str) -> subprocess.CompletedProcess:
    name, *options = shlex.split(command)
    env = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "src"),
        # A sample that ignored its offline default would fail on this address.
        "AZURE_AI_FOUNDRY_ENDPOINT": "https://offline.invalid/",
    }
    return subprocess.run(
        [sys.executable, str(SAMPLES / name), *options],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )


@pytest.fixture(scope="module")
def finished() -> dict[str, subprocess.CompletedProcess]:
    """Every command, run a few at a time because starting Python takes the longest."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(zip(COMMANDS, pool.map(run, COMMANDS), strict=True))


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch):
    """A client on the stand-in, plus every request it received."""
    requests: list[dict] = []
    post = offline_server._Handler.do_POST

    def do_POST(self) -> None:
        read = self.rfile.read

        def keep(size: int) -> bytes:
            data = read(size)
            auth = "bearer" if self.headers["Authorization"] else "key"
            requests.append({"path": self.path, "auth": auth, "body": json.loads(data)})
            return data

        self.rfile = SimpleNamespace(read=keep, close=self.rfile.close, closed=False)
        post(self)

    monkeypatch.setattr(offline_server._Handler, "do_POST", do_POST)
    return SimpleNamespace(client=foundry_client.connect(), requests=requests)


@pytest.mark.parametrize("command", COMMANDS)
def test_documented_command_runs_offline(finished, command: str) -> None:
    done = finished[command]
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Nothing is sent to Azure" in done.stdout


def test_sample_sends_the_same_request_as_the_measured_runs(recorded) -> None:
    messages = foundry_client.load_task("span-gaps")
    reply = foundry_client.ask(recorded.client, "model-router", messages)
    measured = AzureModelRouterClient(
        config=FoundryConfig(endpoint="https://unused/", deployment="model-router"),
        sdk_client=recorded.client,
        max_output_tokens=8192,
    ).complete({"messages": messages})
    ours, theirs = recorded.requests
    assert ours == theirs
    assert (reply.model, reply.text) == (measured.model, measured.content)


@pytest.mark.parametrize("details", [
    {},
    {"prompt_tokens_details": {"cached_tokens": 40}},
    {"prompt_tokens_details": {"cached_tokens": 999}},
    {"completion_tokens_details": {"reasoning_tokens": 60}},
    {"completion_tokens_details": {"reasoning_tokens": 999}},
])
def test_sample_counts_tokens_like_the_measured_runs(details: dict) -> None:
    usage = CompletionUsage(prompt_tokens=100, completion_tokens=80, total_tokens=180, **details)
    reply = foundry_client.Reply("d", "m", "", "stop", usage, 0.0)
    assert reply.tokens == _usage_from_response(SimpleNamespace(usage=usage))


@pytest.mark.parametrize(("answer", "reasoning"), [(50, 124), (300, 124)])
def test_answer_tokens_survive_when_reasoning_is_reported_on_top(answer, reasoning) -> None:
    """Grok's total is prompt + completion + reasoning. We used to record its answers as 0."""
    usage = CompletionUsage(
        prompt_tokens=663, completion_tokens=answer, total_tokens=663 + answer + reasoning,
        completion_tokens_details={"reasoning_tokens": reasoning},
    )
    reply = foundry_client.Reply("d", "grok", "", "stop", usage, 0.0)
    assert reply.tokens["output"] == answer
    assert reply.tokens == _usage_from_response(SimpleNamespace(usage=usage))


def test_live_client_signs_in_with_entra_and_keeps_the_read_timeout(monkeypatch) -> None:
    pytest.importorskip("azure.identity")
    monkeypatch.setenv("AZURE_AI_FOUNDRY_ENDPOINT", offline_server.start())
    monkeypatch.setattr("azure.identity.get_bearer_token_provider", lambda *a: lambda: "token")
    client = foundry_client.connect(live=True)
    assert client.timeout.read == 180 and client.max_retries == 0
    reply = foundry_client.ask(client, "gpt-5.6-sol", foundry_client.load_task("span-gaps"))
    assert reply.model == "gpt-5.6-sol"


@pytest.mark.parametrize("candidates", [["one"], ["one", "two"]])
@pytest.mark.parametrize("threshold", [0.0, 0.55, 0.75, 1.1])
def test_choose_approach_follows_the_budget_gate(candidates, threshold, monkeypatch) -> None:
    monkeypatch.setattr(choose_approach, "call_in_parallel", lambda *args: "compare")
    monkeypatch.setattr(choose_approach, "try_in_order", lambda *args: "ordered")
    gate = BudgetGate(compare_min_value=threshold)
    for task in offline_server.TASKS:
        chosen = choose_approach.answer(None, task, candidates, threshold)
        assert chosen == gate.decide(task, tuple(candidates)).selection_mode


def test_mode_per_request_reaches_the_router(finished) -> None:
    # Like Azure, the stand-in ignores the mode unless the preview header is there.
    answered = re.findall(r"answered by (\S+)", finished["mode_per_request.py"].stdout)
    assert answered == ["grok-4-1-fast-reasoning", "gpt-5.4-2026-03-05", "gpt-5.5-2026-04-24"]


def test_program_for_your_own_project_runs_as_published(tmp_path: Path) -> None:
    pytest.importorskip("azure.identity")
    pages = [ROOT / "docs" / lang / "manual" / "foundry-samples.md" for lang in ("ko", "en")]
    block = re.compile(r'```python title="ask_router.py"\n(.*?)```', re.S)
    korean, english = (block.search(page.read_text("utf-8"))[1] for page in pages)
    assert korean == english
    program = tmp_path / "ask_router.py"
    program.write_text(korean, "utf-8")
    done = run_on_the_stand_in(program)
    assert done.returncode == 0, done.stderr
    assert "answered by" in done.stdout and "This is an offline reply" in done.stdout


def run_on_the_stand_in(program: Path, *arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SAMPLES / "offline_server.py"), "--run", str(program), *arguments],
        cwd=program.parent, capture_output=True, text=True, timeout=60,
    )


def test_offline_run_connects_only_to_the_stand_in(tmp_path: Path, monkeypatch) -> None:
    pytest.importorskip("azure.identity")
    program = tmp_path / "own_address.py"
    program.write_text(
        "from openai import AzureOpenAI\n"
        "client = AzureOpenAI(azure_endpoint='https://offline.invalid', api_version='2024-10-21',\n"
        "                     api_key='real', max_retries=0)\n"
        "client.chat.completions.create(model='m', messages=[{'role': 'user', 'content': 'x'}])\n",
        "utf-8",
    )
    # A web proxy on this computer must not get the request either.
    monkeypatch.setenv("https_proxy", offline_server.start())
    done = run_on_the_stand_in(program)
    assert done.returncode != 0
    assert done.stderr.count("\n") < 5
    assert "tried to connect to offline.invalid:443" in done.stderr


def test_offline_run_signs_in_with_any_credential(tmp_path: Path) -> None:
    pytest.importorskip("azure.identity")
    program = tmp_path / "sign_in.py"
    program.write_text(
        "from azure.identity import AzureCliCredential, DefaultAzureCredential\n"
        "with DefaultAzureCredential(exclude_environment_credential=True) as credential:\n"
        "    print(credential.get_token('').token, AzureCliCredential().get_token('').token)\n",
        "utf-8",
    )
    assert run_on_the_stand_in(program).stdout == "offline offline\n"


def test_offline_run_keeps_the_programs_folder_and_arguments(tmp_path: Path) -> None:
    pytest.importorskip("azure.identity")
    (tmp_path / "helper.py").write_text("GREETING = 'hello'\n", "utf-8")
    program = tmp_path / "uses_helper.py"
    program.write_text("import sys, helper\nprint(helper.GREETING, sys.argv[1:])\n", "utf-8")
    assert "hello ['--name', 'x']" in run_on_the_stand_in(program, "--name", "x").stdout


def test_wrong_deployment_name_fails_and_is_named(finished) -> None:
    done = run("first_call.py --deployment modle-router")
    assert done.returncode != 0
    assert done.stderr.rstrip().endswith("has a deployment called 'modle-router'.")


@pytest.mark.parametrize("name", ["auto", "my-router"])
def test_stand_in_knows_the_readers_own_router(name: str, monkeypatch, recorded) -> None:
    monkeypatch.setenv("AZURE_AI_FOUNDRY_MODEL_ROUTER", "my-router")
    reply = foundry_client.ask(recorded.client, name, foundry_client.load_task("span-gaps"))
    assert reply.model == "grok-4-1-fast-reasoning"


@pytest.mark.parametrize("page", [
    "docs/ko/manual/foundry-samples.md",
    "docs/en/manual/foundry-samples.md",
    "samples/foundry/README.md",
])
def test_every_sample_is_listed(page: str) -> None:
    text = (ROOT / page).read_text("utf-8")
    assert [name for name in SHOWN if name not in text] == []


def test_setup_creates_every_deployment_the_samples_call() -> None:
    script = (SAMPLES / "create_deployments.sh").read_text("utf-8")
    created = set(re.findall(r"^create_(?:router|model) (\S+)", script, re.M))
    assert {*try_in_order.CANDIDATES, *compare_routes.ROUTES.values()} <= created


def test_every_page_leads_to_the_samples() -> None:
    texts = {path.relative_to(ROOT).as_posix(): path.read_text("utf-8") for path in PAGES}
    assert [page for page, text in texts.items() if "foundry-samples.md" not in text
            and not page.endswith("/foundry-samples.md")] == []
    linked = {name for text in texts.values()
              for name in re.findall(r"/blob/main/samples/foundry/([\w.]+)", text)}
    assert linked <= {path.name for path in SAMPLES.iterdir()}


def test_both_languages_show_the_same_samples() -> None:
    def shown(lang: str) -> dict[str, list[str]]:
        root = ROOT / "docs" / lang
        return {
            path.relative_to(root).as_posix(): re.findall(
                r'--8<-- "samples/foundry/([^"]+)"|^ *python3? samples/foundry/([^#\n]*?) *(?:#|$)',
                path.read_text("utf-8"), re.M)
            for path in root.rglob("*.md")
        }
    korean, english = shown("ko"), shown("en")
    shared = korean.keys() & english.keys()
    assert {page: korean[page] for page in shared} == {page: english[page] for page in shared}
