"""The curl, Node.js, v1, record and proxy samples do what they say.

test_foundry_samples.py already runs every Python sample. These tests check what each sample
sends, that a saved file gives away any change, and that the proxy preset uses real rates.
Nothing here calls Azure.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest

pytest.importorskip("openai")

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples" / "foundry"
sys.path.insert(0, str(SAMPLES))

import first_call  # noqa: E402
import first_call_v1  # noqa: E402
import foundry_client  # noqa: E402
import offline_server  # noqa: E402
import openai  # noqa: E402
from calculate_cost import CARD  # noqa: E402
from openai.types import CompletionUsage  # noqa: E402
from record_calls import record, verify  # noqa: E402

from router.ledger.record import canonical_json, stable_hash  # noqa: E402
from router.pricing import TokenRates  # noqa: E402
from router.proxy_config import load_proxy_preset  # noqa: E402
from router.rate_card import RateCardV2  # noqa: E402

RATES = RateCardV2.from_yaml(CARD)
SDK = tuple(map(int, openai.__version__.split(".")[:2]))
needs_curl = pytest.mark.skipif(
    not (shutil.which("bash") and shutil.which("curl")), reason="needs bash and curl"
)


@pytest.fixture
def received(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[dict]:
    """The requests that reach the stand-in. The first one comes from first_call.py."""
    requests: list[dict] = []

    class Recorder(offline_server._Handler):
        def do_POST(self) -> None:
            data = self.rfile.read(int(self.headers["Content-Length"]))
            path = self.requestline.split()[1]  # self.path hides a double slash
            token = self.headers["Authorization"]
            requests.append({"path": path, "body": json.loads(data), "token": token})
            self.rfile = io.BytesIO(data)
            super().do_POST()

    monkeypatch.setattr(offline_server, "_Handler", Recorder)
    monkeypatch.setattr(sys, "argv", ["first_call.py"])
    monkeypatch.delenv("AZURE_AI_FOUNDRY_MODEL_ROUTER", raising=False)
    monkeypatch.chdir(tmp_path)  # away from any .env file
    first_call.main()
    return requests


@needs_curl
def test_curl_sample_runs_offline_and_sends_the_same_request(
    capsys, received: list[dict], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    printed = capsys.readouterr().out.splitlines()  # by first_call.py
    log = tmp_path / "arguments"
    fake = tmp_path / "bin" / "curl"  # writes down its arguments, then runs the real curl
    fake.parent.mkdir()
    fake.write_text(
        f'#!/bin/sh\nprintf "%s\\0" "$@" >>"{log}"\nexec "{shutil.which("curl")}" "$@"\n'
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")

    # The stand-in shares this stderr, so run() would time out if the script left it running.
    done = subprocess.run(
        ["bash", str(SAMPLES / "first_call.sh")], capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Nothing is sent to Azure" in done.stdout
    assert next(line for line in printed if line.startswith("answered:")) in done.stdout
    assert '"prompt_tokens"' in done.stdout

    arguments = log.read_text("utf-8").split("\0")
    url = urlsplit(next(value for value in arguments if value.startswith("http")))
    assert url.hostname == "127.0.0.1"
    assert f"{url.path}?{url.query}" == received[0]["path"]
    assert json.loads(arguments[arguments.index("-d") + 1]) == received[0]["body"]
    assert "api-key: offline" in arguments


@needs_curl
def test_published_curl_section_sends_the_token_without_printing_it(received: list[dict]) -> None:
    text = (SAMPLES / "first_call.sh").read_text("utf-8")
    section = text.split("[start:curl]\n")[1].split("# --8<-- [end:curl]")[0]
    script = f'set -euo pipefail\naz() {{ echo "token-for-$4"; }}\n{section}'
    done = subprocess.run(
        ["bash", "-c", script],
        env={
            **os.environ,
            "AZURE_AI_FOUNDRY_ENDPOINT": offline_server.start() + "/",
            "deployment": "model-router",
            "body": json.dumps(received[0]["body"]),
        },
        capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0, done.stderr
    assert "token-for" not in done.stdout + done.stderr
    token = "Bearer token-for-https://cognitiveservices.azure.com"
    assert received[1] == {**received[0], "token": token}


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_node_sample_is_valid_javascript() -> None:
    subprocess.run(["node", "--check", str(SAMPLES / "first_call.mjs")], check=True, timeout=60)


@pytest.mark.skipif(SDK < (1, 106), reason="this openai version can't call a token provider")
def test_v1_sample_sends_a_token_and_the_same_body(
    received: list[dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("azure.identity")
    monkeypatch.setattr(
        "azure.identity.get_bearer_token_provider", lambda _, scope: lambda: f"token-for-{scope}"
    )
    monkeypatch.setenv("AZURE_AI_FOUNDRY_ENDPOINT", offline_server.start() + "/")
    client = first_call_v1.connect_to_v1()
    foundry_client.ask(client, "model-router", foundry_client.load_task("span-gaps"))
    assert received[1] == {
        "path": "/openai/v1/chat/completions",
        "body": received[0]["body"],
        "token": "Bearer token-for-https://ai.azure.com/.default",
    }


def test_v1_sample_refuses_an_sdk_that_would_send_the_function(monkeypatch) -> None:
    pytest.importorskip("azure.identity")
    monkeypatch.setattr(openai, "__version__", "1.105.0")
    with pytest.raises(SystemExit, match="needs openai 1.106.0 or newer. You have 1.105.0"):
        first_call_v1.connect_to_v1()


@pytest.fixture
def saved(tmp_path: Path) -> Path:
    """Four saved calls. The third went to a model that the rate card doesn't have."""
    path = tmp_path / "calls.jsonl"
    usage = CompletionUsage(prompt_tokens=100, completion_tokens=80, total_tokens=180)
    for deployment, model in (
        ("model-router", "grok-4-1-fast-reasoning"),
        ("gpt-5.4-nano", "gpt-5.4-nano-2026-03-17"),
        ("my-model", "model-without-a-rate"),
        ("model-router", "gpt-5.4-2026-03-05"),
    ):
        reply = foundry_client.Reply(deployment, model, "the answer", "stop", usage, 0.1)
        record(path, reply, RATES, router=deployment == "model-router", measured=False)
    return path


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def test_saved_calls_fit_and_hold_no_answer(saved: Path) -> None:
    assert verify(saved, RATES) == []
    assert [row["cost_usd"] is None for row in read(saved)] == [False, False, True, False]
    assert "the answer" not in saved.read_text("utf-8")


def lower_the_cost_and_hash_again(rows: list[dict]) -> None:
    rows[1]["cost_usd"] = "0.000001"
    del rows[1]["record_hash"]
    rows[1]["record_hash"] = stable_hash(rows[1])


@pytest.mark.parametrize(("damage", "expected"), [
    pytest.param(
        lambda rows: rows[1].update(cost_usd="0.000001"),
        ["row 2: the contents", "row 2: cost_usd"], id="edited cost",
    ),
    pytest.param(
        lambda rows: rows[1]["tokens"].update(output=1),
        ["row 2: the contents", "row 2: cost_usd"], id="edited token count",
    ),
    pytest.param(
        lower_the_cost_and_hash_again,
        ["row 2: cost_usd", "row 3: previous_hash"], id="edited cost with a new hash",
    ),
    pytest.param(lambda rows: rows.pop(1), ["row 2: previous_hash"], id="deleted row"),
    pytest.param(
        lambda rows: rows.insert(1, rows.pop(2)),
        ["row 2: previous_hash", "row 3: previous_hash", "row 4: previous_hash"],
        id="swapped rows",
    ),
    pytest.param(lambda rows: rows.clear(), ["there are no rows"], id="empty file"),
])
def test_verify_names_the_row_that_changed(saved: Path, damage, expected: list[str]) -> None:
    rows = read(saved)
    damage(rows)
    saved.write_text("".join(canonical_json(row) + "\n" for row in rows), "utf-8")
    problems = verify(saved, RATES)
    assert len(problems) == len(expected), problems
    for problem, start in zip(problems, expected, strict=True):
        assert problem.startswith(start)


def test_proxy_preset_uses_the_rate_card_and_needs_both_variables() -> None:
    local, foundry = load_proxy_preset(SAMPLES / "local_then_foundry.yaml").targets
    assert (local.provider, foundry.provider) == ("ollama", "azure_openai")

    rates = RATES.rates_for(RATES.resolve_pricing_key(foundry.model))
    kinds = ("input", "cached", "output", "reasoning")
    assert foundry.rates == TokenRates(*(float(getattr(rates, kind)) for kind in kinds))

    # The proxy skips a step that isn't configured, so nothing goes to Azure by accident.
    key = {"AZURE_AI_FOUNDRY_API_KEY": "key"}
    endpoint = {"AZURE_AI_FOUNDRY_ENDPOINT": "https://offline.invalid/"}
    ready = [foundry.is_configured(env)[0] for env in ({}, key, endpoint, {**key, **endpoint})]
    assert ready == [False, False, False, True]
