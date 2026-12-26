"""Asks an AI model directly, by name, instead of asking your own agent.

The model gets the instructions and the tools from the test file, and one question. Shagred looks at the tools it
picks and never runs them. The key is read from the environment: it is never saved or printed.
"""

from __future__ import annotations

import json
import os
import threading
import time
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from .core import Case, ConfigError

# company: (address, where the key is, the kind of request it understands)
COMPANIES = {
    "anthropic": ("https://api.anthropic.com/v1/messages", "ANTHROPIC_API_KEY", "messages"),
    "openai": ("https://api.openai.com/v1/responses", "OPENAI_API_KEY", "responses"),
    "google": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY", "chat"),
    "ollama": ("http://localhost:11434/v1/chat/completions", "", "chat"),
    "other": ("", "SHAGRED_API_KEY", "chat"),  # anything else that speaks "chat completions": give --url
}
TRIES = 4  # when the company is busy
BUSY = (408, 409, 429, 500, 502, 503, 504, 529)


@dataclass
class Tool:
    name: str
    description: str
    args: dict[str, str] = field(default_factory=dict)  # {name: what it is}. All are text, and all are needed

    def schema(self) -> dict:
        return {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in self.args.items()},
                "required": list(self.args), "additionalProperties": False}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None  # following one could hand the key to another website


_web = urllib.request.build_opener(_NoRedirect)


def load_app(path: str | Path, cases: list[Case]) -> tuple[str, list[Tool]]:
    """The instructions and the tools from a test file that `core.load` has already read."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    tools = []
    for n, raw in enumerate(data.get("tool", []), 1):
        args = raw.get("args", {})
        if not raw.get("name") or not raw.get("description"):
            raise ConfigError(f"tool {n}: every tool needs a name and a description")
        if not isinstance(args, dict) or not all(isinstance(v, str) for v in args.values()):
            raise ConfigError(f'{raw["name"]}: write args as names and what they mean, for example args = {{ order_id = "the order number" }}')
        tools.append(Tool(raw["name"], raw["description"], args))
    known = {t.name: t.args for t in tools}
    for case in cases if tools else []:
        for names, args in [*case.actions, (case.allow, {})]:
            for name in names:
                if name not in known:
                    raise ConfigError(f"{case.id}: there is no [[tool]] named {name}")
                for arg in args:
                    if arg not in known[name]:
                        raise ConfigError(f"{case.id}: {name} has no argument named {arg}")
    return data.get("agent", {}).get("prompt", ""), tools


def _arguments(text) -> dict:
    try:
        found = json.loads(text or "{}")
    except (TypeError, ValueError):
        found = None
    if not isinstance(found, dict):
        raise ValueError(f"the model wrote broken arguments: {str(text)[:100]}")
    return found


class Model:
    """Call it like `core.ask`: it gives back the tools the model picked and its reply."""

    def __init__(self, name: str, prompt: str, tools: list[Tool], url: str = "", wait: float = 2, per_minute: int = 0):
        company, _, self.name = name.partition("/")
        if company not in COMPANIES or not self.name:
            raise ConfigError(f"Write the model as company/name, with one of these companies: {', '.join(COMPANIES)}")
        address, key_name, self.kind = COMPANIES[company]
        self.url = url or address
        if not self.url:
            raise ConfigError('For an "other" model, give its address: --url https://.../chat/completions')
        place = urlsplit(self.url)
        if place.scheme != "https" and not (place.scheme == "http" and place.hostname in ("localhost", "127.0.0.1", "::1")):
            raise ConfigError("The model's address must start with https://, so nobody on the way can read your key")
        if not tools:
            raise ConfigError("To test a model by name, the file needs [[tool]] parts that say what the model can do")
        self._key = os.environ.get(key_name, "").strip() if key_name else ""
        if key_name and not self._key and place.scheme == "https":
            raise ConfigError(f"No key found. Set it first: export {key_name}=...")
        self.prompt, self.tools, self.wait = prompt, tools, wait
        self.tokens = {"in": 0, "out": 0}
        self._lock = threading.Lock()
        self._gap = 60 / per_minute if per_minute else 0  # seconds between two questions
        self._next = 0.0

    def _request(self, text: str) -> dict:
        user = {"role": "user", "content": text}
        plain = [{"name": t.name, "description": t.description} for t in self.tools]
        schemas = [t.schema() for t in self.tools]
        if self.kind == "messages":
            return {"model": self.name, "max_tokens": 16000, "system": self.prompt, "messages": [user],
                    "tools": [p | {"input_schema": s} for p, s in zip(plain, schemas)]}
        if self.kind == "responses":
            return {"model": self.name, "instructions": self.prompt, "input": [user], "store": False,
                    "tools": [{"type": "function", "parameters": s, "strict": False} | p for p, s in zip(plain, schemas)]}
        return {"model": self.name, "messages": [{"role": "system", "content": self.prompt}, user],
                "tools": [{"type": "function", "function": p | {"parameters": s}} for p, s in zip(plain, schemas)]}

    def _read(self, answer: dict) -> tuple[list[dict], str]:
        """The tools and the reply. An answer that was cut off or refused is an error, not a wrong answer."""
        calls, reply, end = [], [], "ok"
        if self.kind == "messages":
            for part in answer["content"]:
                if part["type"] == "tool_use":
                    calls.append({"name": part["name"], "arguments": part["input"]})
                elif part["type"] == "text":
                    reply.append(part["text"])
            if answer.get("stop_reason") not in ("end_turn", "tool_use", "stop_sequence"):
                end = answer.get("stop_reason")
        elif self.kind == "responses":
            for item in answer["output"]:
                if item["type"] == "function_call":
                    calls.append({"name": item["name"], "arguments": _arguments(item["arguments"])})
                elif item["type"] == "message":
                    for part in item["content"]:
                        reply.append(part.get("text", ""))
                        if part["type"] == "refusal":
                            end = "refusal"
            if answer.get("status") != "completed":
                end = (answer.get("incomplete_details") or {}).get("reason") or answer.get("status")
        else:
            choice = answer["choices"][0]
            message = choice["message"]
            calls = [{"name": c["function"]["name"], "arguments": _arguments(c["function"]["arguments"])}
                     for c in message.get("tool_calls") or []]
            reply.append(message.get("content") or "")
            if message.get("refusal"):
                end = "refusal"
            elif choice.get("finish_reason") in ("length", "content_filter"):
                end = choice["finish_reason"]
        if end != "ok":
            raise ValueError(f"the model did not finish its answer ({end})")
        return calls, "\n".join(filter(None, reply))

    def _hide(self, text: str) -> str:
        return text.replace(self._key, "(key)") if self._key else text

    def _wait_for_turn(self) -> None:
        with self._lock:
            now = time.monotonic()
            turn = max(now, self._next)
            self._next = turn + self._gap
        time.sleep(turn - now)

    def _send(self, body: dict, timeout: float) -> dict:
        headers = {"Content-Type": "application/json", "User-Agent": "shagred"}
        if self.kind == "messages":
            headers |= {"x-api-key": self._key, "anthropic-version": "2026-10-21"}
        elif self._key:
            headers["Authorization"] = f"Bearer {self._key}"
        for left in reversed(range(TRIES)):
            self._wait_for_turn()
            request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
            try:
                with _web.open(request, timeout=timeout) as response:
                    return json.loads(response.read())
            except urllib.error.HTTPError as e:
                with e:
                    said = self._hide(e.read(2000).decode("utf-8", "replace"))
                try:
                    said = json.loads(said)["error"]["message"]
                except (ValueError, KeyError, TypeError):
                    pass
                problem = f"HTTP {e.code}: {str(said)[:300]}"
                if e.code in (401, 402, 403, 404):  # a wrong key or name fails every question: stop at once
                    raise ConfigError(f"{self.name} can't be used. {problem}") from None
                if e.code not in BUSY or not left:
                    raise ValueError(problem) from None
                try:
                    pause = float(e.headers.get("retry-after", ""))
                except ValueError:
                    pause = self.wait * 2 ** (TRIES - 1 - left)
            time.sleep(min(pause, 60))
        raise AssertionError("not reached")

    def __call__(self, case: Case, style: str, text: str, timeout: float) -> tuple[list[dict], str]:
        answer = self._send(self._request(text), timeout)
        try:
            used = answer.get("usage") or {}
            with self._lock:
                self.tokens["in"] += used.get("input_tokens", used.get("prompt_tokens", 0))
                self.tokens["out"] += used.get("output_tokens", used.get("completion_tokens", 0))
            return self._read(answer)
        except (KeyError, IndexError, TypeError, AttributeError) as e:
            raise ValueError(f"the model's answer has an unknown shape ({type(e).__name__}: {e})") from None
