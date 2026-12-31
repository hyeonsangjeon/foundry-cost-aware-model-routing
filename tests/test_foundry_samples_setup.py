"""The setup samples send what they print, and the run plan matches the experiments.

The shell scripts call a fake ``az`` that writes down its arguments. The access check talks
to a server on this machine. Nothing here needs Azure, the Azure CLI or the Bicep compiler.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples" / "foundry"
sys.path.insert(0, str(SAMPLES))

import check_access  # noqa: E402

from router import cli  # noqa: E402
from router.doctor import ROUTING_MODE_API_VERSION, evaluate_deployment_modes  # noqa: E402
from router.run_plan import LocalRunConfig, resolve_run_plan  # noqa: E402

PLAN = SAMPLES / "four_routes.example.yaml"
PREREGISTRATION = ROOT / "benchmarks" / "original-coding" / "prereg-03d3-router-modes.md"
RESOURCE = (
    "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/demo-group"
    "/providers/Microsoft.CognitiveServices/accounts/demo"
)
MODES = {"model-router-cost": "cost", "model-router": "balanced", "model-router-quality": "quality"}
DIRECT = {
    "gpt-5.4-nano": "2026-03-17", "gpt-5.4-mini": "2026-03-17",
    "gpt-5.4": "2026-03-05", "gpt-5.6-sol": "2026-07-09",
}

SHOW_RESOURCE = [
    "cognitiveservices", "account", "show", "--resource-group", "demo-group", "--name", "demo",
    "--query", "id", "--output", "tsv",
]
SHOW_USER = ["ad", "signed-in-user", "show", "--query", "id", "--output", "tsv"]
FAKE_AZ = f"""#!{sys.executable}
import json, os, sys
with open(os.environ["AZ_LOG"], "a") as log:
    print(json.dumps(sys.argv[1:]), file=log)
if sys.argv[1] == os.environ.get("AZ_REFUSES"):
    sys.exit("refused")
if sys.argv[1:] == {SHOW_RESOURCE}:
    print("{RESOURCE}")
if sys.argv[1:] == {SHOW_USER}:
    print("signed-in-user-id")
"""


@pytest.fixture
def run_script(tmp_path):
    """Run a shell script and return the process and every ``az`` call it made."""
    az = tmp_path / "az"
    az.write_text(FAKE_AZ)
    az.chmod(0o755)

    def run(name: str, *args: str, **settings: str):
        log = tmp_path / "calls"
        log.write_text("")
        env = {
            **os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            "AZ_LOG": str(log), "RG": "demo-group", "ACCOUNT": "demo", **settings,
        }
        done = subprocess.run(
            ["bash", str(SAMPLES / name), *args],
            env=env, capture_output=True, text=True, timeout=60,
        )
        return done, [json.loads(line) for line in log.read_text().splitlines()]

    return run


def printed_commands(output: str) -> list[list[str]]:
    """The arguments of each ``az`` command in a preview, as a shell would read them."""
    commands = [shlex.split(block) for block in output.split("\n\n")]
    return [words[1:] for words in commands if words[0] == "az"]


def test_create_deployments_sends_only_with_apply(run_script) -> None:
    preview, calls = run_script("create_deployments.sh", CAPACITY="50")
    assert preview.returncode == 0, preview.stderr
    assert calls == [SHOW_RESOURCE]

    applied, calls = run_script("create_deployments.sh", "--apply", CAPACITY="50")
    assert applied.returncode == 0, applied.stderr
    assert calls == [SHOW_RESOURCE, *printed_commands(preview.stdout)]

    def wait_for(name: str) -> list[str]:
        return [
            "resource", "wait", "--created", "--ids", f"{RESOURCE}/deployments/{name}",
            "--api-version", "2025-10-01-preview", "--interval", "5",
        ]

    expected = []
    for name, mode in MODES.items():
        deployment = f"{RESOURCE}/deployments/{name}"
        body = {
            "sku": {"name": "GlobalStandard", "capacity": 50},
            "properties": {
                "model": {"format": "OpenAI", "name": "model-router", "version": "2025-11-18"},
                "routing": {"mode": mode},
            },
        }
        url = f"https://management.azure.com{deployment}?api-version=2025-10-01-preview"
        expected.append(["rest", "--method", "put", "--url", url, "--body", body])
        expected.append(wait_for(name))
    for name, version in DIRECT.items():
        expected.append([
            "cognitiveservices", "account", "deployment", "create",
            "--resource-group", "demo-group", "--name", "demo", "--deployment-name", name,
            "--model-format", "OpenAI", "--model-name", name, "--model-version", version,
            "--sku-name", "GlobalStandard", "--sku-capacity", "50",
        ])
        expected.append(wait_for(name))
    sent = [[*c[:-1], json.loads(c[-1])] if c[0] == "rest" else c for c in calls[1:]]
    assert sent == expected


@pytest.mark.parametrize(("args", "settings", "principal"), [
    ([], {}, ["signed-in-user-id", "User", "Cognitive Services OpenAI User"]),
    (["app-id"], {"PRINCIPAL_TYPE": "ServicePrincipal", "ROLE": "role-id"},
     ["app-id", "ServicePrincipal", "role-id"]),
])
def test_grant_access_gives_one_role_on_one_resource(run_script, args, settings, principal) -> None:
    lookups = [SHOW_RESOURCE] if args else [SHOW_RESOURCE, SHOW_USER]
    grant = [
        "role", "assignment", "create", "--role", principal[2],
        "--assignee-object-id", principal[0], "--assignee-principal-type", principal[1],
        "--scope", RESOURCE,
    ]
    preview, calls = run_script("grant_access.sh", *args, **settings)
    assert (calls, printed_commands(preview.stdout)) == (lookups, [grant])
    applied, calls = run_script("grant_access.sh", *args, "--apply", **settings)
    assert (applied.returncode, calls) == (0, [*lookups, grant])


@pytest.mark.parametrize("name", ["create_deployments.sh", "grant_access.sh"])
def test_scripts_stop_before_azure_on_a_typo_or_a_missing_setting(run_script, name) -> None:
    for args, settings in [(["--aply"], {}), ([], {"RG": ""}), ([], {"ACCOUNT": ""})]:
        done, calls = run_script(name, *args, **settings)
        assert done.returncode != 0 and calls == []


def test_create_deployments_stops_when_azure_refuses_a_request(run_script) -> None:
    done, calls = run_script("create_deployments.sh", "--apply", AZ_REFUSES="rest")
    assert done.returncode != 0
    assert [call[0] for call in calls] == ["cognitiveservices", "rest"]


def test_bicep_has_the_same_deployments_as_the_script() -> None:
    bicep = (SAMPLES / "model_router.bicep").read_text(encoding="utf-8")
    assert dict(re.findall(r"name: '([^']+)', mode: '([^']+)'", bicep)) == MODES
    assert dict(re.findall(r"^  { name: '([^']+)', version: '([^']+)' }", bicep, re.M)) == DIRECT


@pytest.fixture
def azure(monkeypatch):
    """A local server for the resource and the management plane, with a made-up token."""
    pytest.importorskip("azure.identity")
    fake = SimpleNamespace(replies={}, requests=[])

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            fake.requests.append((self.path, self.headers["Authorization"]))
            status, reply = fake.replies.get(self.path, (404, {}))
            self.send_response(status)
            if status == 302:
                self.send_header("Location", reply)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    fake.url = f"http://127.0.0.1:{server.server_port}"
    credential = SimpleNamespace(get_token=lambda scope: SimpleNamespace(token="secret-token"))
    monkeypatch.setattr("azure.identity.DefaultAzureCredential", lambda: credential)
    monkeypatch.setenv("AZURE_AI_FOUNDRY_ENDPOINT", f"{fake.url}/")
    monkeypatch.setattr(check_access, "MANAGEMENT", fake.url)
    monkeypatch.setattr(check_access, "load_dotenv_file", lambda: None)
    monkeypatch.setattr(sys, "argv", ["check_access.py", "--live"])
    yield fake
    server.shutdown()
    server.server_close()


MODELS = "/openai/models?api-version=2024-10-21"


@pytest.mark.parametrize(("status", "answer"), [
    (200, True), (401, False), (403, False), (404, None), (500, None),
])
def test_check_access_agrees_with_the_doctor(azure, capsys, status, answer) -> None:
    azure.replies[MODELS] = (status, {"data": []})
    plan = SimpleNamespace(execution={"endpoint": {"data_plane": azure.url}})
    assert cli._doctor_rbac_probe(plan)() is answer
    assert check_access.has_access(azure.url, "secret-token") is answer

    problem = ""
    try:
        check_access.main()
    except SystemExit as stopped:
        problem = str(stopped)
    assert bool(problem) is (answer is not True)
    output = capsys.readouterr()
    assert "secret-token" not in output.out + output.err + problem
    assert azure.requests == [(MODELS, "Bearer secret-token")] * 3


@pytest.mark.parametrize("address", ["offline.invalid", "https://offline.invalid", "https://a b/"])
def test_check_access_is_unsure_about_a_wrong_address(address: str) -> None:
    assert check_access.has_access(address, "secret-token") is None


def test_check_access_keeps_the_token_out_of_redirects(azure) -> None:
    azure.replies[MODELS] = (302, "/elsewhere")
    check_access.has_access(azure.url, "secret-token")
    assert azure.requests == [(MODELS, "Bearer secret-token"), ("/elsewhere", None)]


def test_check_access_reads_a_resource_only_with_live(azure, monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["check_access.py", "--resource-id", RESOURCE])
    with pytest.raises(SystemExit):
        check_access.main()
    assert azure.requests == []


def test_check_access_reads_the_mode_of_every_deployment(azure, monkeypatch, capsys) -> None:
    def deployment(name: str, model: str, version: str, **settings: object) -> dict:
        properties = {"model": {"name": model, "version": version}, **settings}
        return {"name": name, "properties": properties}

    router = ("model-router", "2025-11-18")
    first = f"{RESOURCE}/deployments?api-version={ROUTING_MODE_API_VERSION}"
    azure.replies = {
        MODELS: (200, {"data": []}),
        first: (200, {
            "value": [
                deployment("model-router-cost", *router, routing={"mode": "Cost"}),
                deployment("model-router", *router),
            ],
            "nextLink": f"{azure.url}/page-2",
        }),
        "/page-2": (200, {"value": [deployment("gpt-5.6-sol", "gpt-5.6-sol", "2026-07-09")]}),
    }
    monkeypatch.setattr(sys, "argv", ["check_access.py", "--live", "--resource-id", RESOURCE])
    check_access.main()
    rows = [line.split() for line in capsys.readouterr().out.splitlines()[-3:]]
    assert rows == [
        ["model-router-cost", *router, "Cost"],
        ["model-router", *router, "Balanced"],
        ["gpt-5.6-sol", "gpt-5.6-sol", "2026-07-09", "-"],
    ]


def test_run_plan_matches_the_preregistered_comparison() -> None:
    config = LocalRunConfig.from_yaml(PLAN)
    plan = resolve_run_plan(config, env={})
    text = PREREGISTRATION.read_text(encoding="utf-8")
    agreed = yaml.safe_load(re.search(r"```yaml\n(experiment_spec_hash.*?)```", text, re.S)[1])

    assert plan.planned_cells == 288 and plan.repetitions == agreed["repetitions"]
    assert [arm["id"] for arm in plan.arms] == agreed["arm_set"]
    assert [arm["deployment"] for arm in plan.arms] == [*MODES, "gpt-5.6-sol"]
    assert plan.execution["workload"]["fingerprint"] == agreed["workload_fingerprint"]
    assert plan.execution["request"]["max_output_tokens"] == agreed["max_output_tokens"]
    assert plan.budget_usd == float(agreed["budget_usd"])
    assert plan.max_transport_attempts == agreed["transport_attempts_per_cell"]["max"]
    assert plan.execution["retry"]["read_timeout_seconds"] == 180
    for name, seconds in agreed["transport_timeouts"].items():
        assert plan.execution["retry"][f"{name}_timeout_seconds"] == seconds
    assert plan.execution["estimand"] == agreed["estimand"]
    assert config.data["benchmark"]["quality_gate"] == agreed["quality_gate"]

    # What the management plane returned for the deployments in experiments 11-13.
    live = {
        "model-router-cost": {"routing": {"mode": "Cost"}},
        "model-router": {},
        "model-router-quality": {"routing": {"mode": "Quality"}},
        "gpt-5.6-sol": {"model": {"name": "gpt-5.6-sol", "version": "2026-07-09"}},
    }
    assert evaluate_deployment_modes(plan.arms, live)[0] is True


def test_doctor_finds_the_tasks_next_to_the_plan(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    config = LocalRunConfig.from_yaml(PLAN)
    plan = resolve_run_plan(config, env={})
    assert cli._doctor_inputs_from_plan(plan, config, deps_present=True).workload_ok


def test_run_plan_works_after_the_copy_its_header_describes() -> None:
    text = PLAN.read_text(encoding="utf-8").replace("../../", "")
    copied = LocalRunConfig.from_mapping(yaml.safe_load(text), base_dir=ROOT)
    assert resolve_run_plan(copied, env={}).planned_cells == 288
