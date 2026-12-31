"""A small stand-in for Azure, so every sample runs without an account.

It takes the same requests as a Foundry resource and answers in the same JSON shape.
The code in its answers comes from the benchmark's own fixtures, and the token counts
are made up. Use it to see how a sample works, not to judge a model.

    python samples/foundry/offline_server.py --port 8123
    python samples/foundry/offline_server.py --run my_program.py

--run tries your own Python program for free. It sets AZURE_AI_FOUNDRY_ENDPOINT to the
stand-in, signs in with a made-up token and stops the program if it connects anywhere else.
It can't watch other processes that your program starts.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import runpy
import socket
import sys
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BENCHMARK = Path(__file__).resolve().parents[2] / "benchmarks" / "original-coding"
TASKS = [json.loads(line) for line in (BENCHMARK / "tasks.jsonl").read_text("utf-8").splitlines()]

# The models that answered on each router deployment in experiment 12.
ROUTERS = {
    "model-router-cost": ["grok-4-1-fast-reasoning"],
    "model-router": ["gpt-5.4-2026-03-05", "gpt-5.5-2026-04-24", "grok-4-1-fast-reasoning"],
    "model-router-quality": ["gpt-5-2025-08-07", "gpt-5.5-2026-04-24"],
}
MODES = {"cost": "model-router-cost", "balanced": "model-router", "quality": "model-router-quality"}
DIRECT = [
    "gpt-5.4-nano", "gpt-5.4-mini", "gpt-5.4", "gpt-5.6-sol", "gpt-5.6-terra",
    "offline-busy", "offline-slow",  # one says HTTP 429 first, the other takes a second
]
# Tasks the two small models get wrong here, so a sample has something to retry.
TOO_HARD = {"gpt-5.4-nano": {"medium", "hard"}, "gpt-5.4-mini": {"hard"}}
SECONDS = {"gpt-5.4-nano": 0.1, "gpt-5.4-mini": 0.15}  # 0.2 for the others
REASONING = 640

_seen: dict[tuple[str, str], int] = {}
_lock = threading.Lock()


def answer(deployment: str, body: dict) -> tuple[int, dict]:
    """The HTTP status and JSON body for one chat completion."""
    pool = _models(deployment, body)
    if pool is None:
        known = ", ".join([*ROUTERS, *DIRECT[:5]])
        return 404, {"error": {
            "code": "DeploymentNotFound",
            "message": f"The stand-in has no deployment called {deployment!r}. It has {known}. "
            "If this is your router, set AZURE_AI_FOUNDRY_MODEL_ROUTER to its name.",
        }}
    if body.get("stream"):
        return 400, {"error": {"code": "400", "message": "The stand-in can't stream a reply."}}
    prompt = _text(body["messages"][-1])
    with _lock:
        repeats = _seen[deployment, prompt] = _seen.get((deployment, prompt), 0) + 1

    if deployment == "offline-busy" and repeats == 1:
        return 429, {"error": {"code": "429", "message": "Rate limit reached. Try again."}}
    if deployment == "offline-slow":
        time.sleep(1)

    model = pool[zlib.crc32(prompt.encode()) % len(pool)]
    time.sleep(SECONDS.get(model, 0.2))

    text = _code_for(model, prompt)
    finish, reasoning = "stop", 0 if model in TOO_HARD else REASONING
    limit = body.get("max_completion_tokens", 8192)
    if deployment == "model-router-quality" and limit <= 2048:
        # Experiment 11: the whole limit went to reasoning and no code came back.
        text, finish, reasoning = "", "length", limit

    sent, written = sum(len(_text(m)) for m in body["messages"]) // 4, len(text) // 4
    usage = {
        "prompt_tokens": sent,
        # Grok leaves reasoning out of completion_tokens. The total still includes it.
        "completion_tokens": written if model.startswith("grok") else written + reasoning,
        "total_tokens": sent + written + reasoning,
        "completion_tokens_details": {"reasoning_tokens": reasoning},
    }
    if deployment != "gpt-5.4":  # leaves the field out, as some replies may
        cached = sent if repeats > 1 and model.startswith("grok") else 0
        usage["prompt_tokens_details"] = {"cached_tokens": cached}
    return 200, {
        "id": "offline", "object": "chat.completion", "created": 0, "model": model,
        "choices": [{
            "index": 0, "finish_reason": finish,
            "message": {"role": "assistant", "content": text},
        }],
        "usage": usage,
    }


def _models(deployment: str, body: dict) -> list[str] | None:
    """The models that can answer, or None if there is no such deployment."""
    # A request can carry its own routing mode, as in mode_per_request.py.
    mode = str(body.get("routing_config", {}).get("mode")).lower()
    route = MODES.get(mode, deployment)
    if route in ROUTERS:
        return ROUTERS[route]
    if route in {"auto", os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER")}:
        return ROUTERS["model-router"]
    return [route] if route in DIRECT else None


def _text(message: dict) -> str:
    content = message.get("content") or ""  # a message with a tool call has none
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content)


def _code_for(model: str, prompt: str) -> str:
    for task in TASKS:
        if task["user_prompt"] == prompt:
            wrong = task["difficulty"] in TOO_HARD.get(model, ())
            name = "wrong.py" if wrong else "reference.py"
            code = (BENCHMARK / "fixtures" / task["id"] / name).read_text("utf-8")
            return f"```python\n{code}```"
    return "This is an offline reply. Call Azure to ask a real model."


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        path = self.path.partition("?")[0]
        if self.headers["Foundry-Features"] != "ModelRouterControls=V1Preview":
            body.pop("routing_config", None)  # Azure ignores it without this header
        azure = re.fullmatch(r"/openai/deployments/([^/]+)/chat/completions", path)
        if not (self.headers["api-key"] or self.headers["Authorization"]):
            self._send(401, {"error": {"code": "401", "message": "No key or token."}})
        elif azure or path == "/openai/v1/chat/completions":
            self._send(*answer(azure[1] if azure else body["model"], body))
        else:
            message = "The stand-in only answers chat completions."
            self._send(404, {"error": {"code": "404", "message": message}})

    def do_GET(self) -> None:
        if self.path.partition("?")[0] == "/openai/models":
            self._send(200, {"object": "list", "data": [{"id": "model-router"}]})
        else:
            self._send(404, {"error": {"code": "404", "message": "Resource not found"}})

    def _send(self, status: int, payload: dict) -> None:
        data = json.dumps(payload).encode()
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the client stopped waiting

    def log_message(self, *args: object) -> None:
        pass


def start(port: int = 0) -> str:
    """Start the stand-in on a free local port and return its address."""
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = "*"  # don't go through a web proxy
    server = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


def run(program: str, *arguments: str) -> None:
    """Run a Python program with its Azure calls going to the stand-in."""
    address = start()
    os.environ["AZURE_AI_FOUNDRY_ENDPOINT"] = address + "/"
    _sign_in_offline()
    _connect_only_to(address)
    print("Offline replies. Nothing is sent to Azure (measured=false).\n", file=sys.stderr)
    sys.argv = [program, *arguments]
    sys.path[0] = str(Path(program).resolve().parent)  # so it can import its own files
    runpy.run_path(program, run_name="__main__")


def _sign_in_offline() -> None:
    """Let every azure.identity credential return a made-up token without signing in."""
    import azure.identity
    import azure.identity.aio
    from azure.core import credentials

    def now(token: object):
        return lambda *args, **options: token

    def later(token: object):
        async def get(*args: object, **options: object) -> object:
            return token

        return get

    kinds = {"get_token": "AccessToken", "get_token_info": "AccessTokenInfo"}
    for module, answer_with in ((azure.identity, now), (azure.identity.aio, later)):
        for credential in [c for c in vars(module).values() if isinstance(c, type)]:
            for method, kind in kinds.items():
                if hasattr(credential, method):
                    token = getattr(credentials, kind)("offline", int(time.time()) + 3600)
                    setattr(credential, method, answer_with(token))


def _connect_only_to(address: str) -> None:
    """Stop the program when it looks up any address except the stand-in's."""
    look_up = socket.getaddrinfo
    allowed = tuple(address.removeprefix("http://").split(":"))

    def look_up_the_stand_in(host: str | bytes, port: object, *args: object, **options: object):
        name = host.decode() if isinstance(host, bytes) else host
        if (name, str(port)) != allowed:
            print(
                f"Stopped, because the program tried to connect to {name}:{port}. An offline run "
                "only reaches the stand-in, so read the address from AZURE_AI_FOUNDRY_ENDPOINT.",
                file=sys.stderr,
            )
            raise SystemExit(1)
        return look_up(host, port, *args, **options)

    socket.getaddrinfo = look_up_the_stand_in


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--port", type=int, default=8123)
    parser.add_argument(
        "--run", nargs=argparse.REMAINDER, metavar="FILE", help="your own program and its options"
    )
    args = parser.parse_args()
    if args.run == []:
        parser.error("--run needs the path of your program")
    if args.run:
        run(*args.run)
    else:
        print(f"Listening on {start(args.port)} (Ctrl+C to stop)")
        threading.Event().wait()
