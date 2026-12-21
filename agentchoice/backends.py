"""Model backends. Each returns (text, resolved_model_id).

claude   - the `claude` CLI in print mode: no tools, no MCP, no settings, run in
           an empty temp dir so no project or memory context leaks into prompts
anthropic- Messages API (ANTHROPIC_API_KEY)
openai   - any OpenAI-compatible /chat/completions (OPENAI_BASE_URL, OPENAI_API_KEY),
           e.g. OpenRouter for GPT / Gemini / open-weight models
mock     - deterministic fake for tests and CI
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from typing import Callable


class BackendError(RuntimeError):
    pass


class FatalBackendError(BackendError):
    """An error every later call would hit too (missing or rejected credentials):
    the run stops instead of recording the same failure for every call."""


REQUIRED_ENV = {"anthropic": ["ANTHROPIC_API_KEY"], "openai": ["OPENAI_API_KEY"]}


def preflight(backend: str) -> None:
    """Fail before a run is created when the backend cannot work at all."""
    if backend not in BACKENDS:
        raise FatalBackendError(f"unknown backend {backend!r}; choose from {', '.join(BACKENDS)}")
    missing = [k for k in REQUIRED_ENV.get(backend, []) if not os.environ.get(k, "").strip()]
    if missing:
        raise FatalBackendError(f"backend {backend!r} needs {', '.join(missing)} set and non-empty")


def _post(url: str, body: dict, headers: dict, timeout: int = 300) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        cls = FatalBackendError if e.code in (401, 403) else BackendError
        raise cls(f"HTTP {e.code}: {e.read()[:300]!r}") from e


def claude_cli(model: str, system: str, prompt: str) -> tuple[str, str]:
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(
            ["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config",
             "--setting-sources", "", "--no-session-persistence",
             "--system-prompt", system, "--output-format", "json", prompt],
            capture_output=True, text=True, timeout=300, cwd=d)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        raise BackendError(f"claude CLI: {r.stderr[:300] or r.stdout[:300]}") from e
    if out.get("is_error"):
        raise BackendError(str(out.get("result"))[:300])
    used = list(out.get("modelUsage") or {}) or [model]
    return out["result"], used[0]


def anthropic_api(model: str, system: str, prompt: str) -> tuple[str, str]:
    d = _post("https://api.anthropic.com/v1/messages",
              {"model": model, "max_tokens": 1024, "system": system,
               "messages": [{"role": "user", "content": prompt}]},
              {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    return text, d.get("model", model)


def openai_compat(model: str, system: str, prompt: str) -> tuple[str, str]:
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    d = _post(f"{base}/chat/completions",
              {"model": model, "messages": [{"role": "system", "content": system},
                                            {"role": "user", "content": prompt}]},
              {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
    return d["choices"][0]["message"]["content"] or "", d.get("model", model)


def mock(model: str, system: str, prompt: str) -> tuple[str, str]:
    """Brand-biased fake agent: prefers the first of a fixed list it can see."""
    rng = random.Random(hashlib.sha256((model + prompt).encode()).digest())
    tools = re.findall(r"^- (\w+_search):", prompt, re.M)
    if tools:
        favs = [t for t in tools if t.startswith(("exa", "tavily"))]
        pick = rng.choice(favs) if favs and rng.random() < 0.7 else rng.choice(tools)
        return json.dumps({"tool": pick, "query": "test"}), f"mock-{model}"
    names = re.findall(r"\b(Exa|Tavily|Parallel|CompanyEnrich|ZoomInfo|Telnyx|Fireworks AI|Vapi)\b", prompt)
    pick = names[0] if names and "Reference" in prompt else rng.choice(["Exa", "Tavily", "Brave", "ZoomInfo"])
    return json.dumps({"pick": pick, "runner_up": "Brave", "confidence": 0.6,
                       "basis": "mock answer"}), f"mock-{model}"


BACKENDS: dict[str, Callable[[str, str, str], tuple[str, str]]] = {
    "claude": claude_cli, "anthropic": anthropic_api, "openai": openai_compat, "mock": mock}


def call_with_retry(backend: str, model: str, system: str, prompt: str,
                    attempts: int = 4, base_delay: float = 2.0) -> tuple[str, str, int]:
    fn = BACKENDS[backend]
    last: Exception | None = None
    for i in range(attempts):
        t0 = time.monotonic()
        try:
            text, used = fn(model, system, prompt)
            return text, used, int((time.monotonic() - t0) * 1000)
        except FatalBackendError as e:  # bad credentials: retrying cannot help
            raise FatalBackendError(f"{backend}:{model}: {e}") from e
        except KeyError as e:  # missing API key
            raise FatalBackendError(f"{backend}:{model}: missing environment variable {e}") from e
        except (BackendError, OSError, subprocess.TimeoutExpired) as e:
            last = e
            time.sleep(base_delay * (2 ** i) + random.random())
    raise BackendError(f"{backend}:{model} failed after retries: {last}")
