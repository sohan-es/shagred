"""Reads the test file, asks the agent every question, and marks the answers."""

from __future__ import annotations

import http.client
import json
import math
import random
import tomllib
import urllib.request
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path

from .banglish import STYLES, variants

ORDER = ("english", "banglish", *STYLES)

# A gap is called real below this chance. Stricter than the usual 0.05: with simulated agents that were equally good in
# both languages, 0.05 gave up to 11% false alarms, and 0.02 gave up to 7%. It takes at least 6 cases to get below it.
LUCK = 0.02


class ConfigError(Exception):
    """The test file has a mistake the user can fix."""


@dataclass
class Case:
    id: str
    banglish: str
    english: str = ""
    tools: list[str] = field(default_factory=list)  # any one of these is right; empty: no tool
    args: dict = field(default_factory=dict)
    allow: list[str] = field(default_factory=list)  # may be used too, such as a search before the real action
    keep: list[str] = field(default_factory=list)


@dataclass
class Result:
    case: str
    style: str
    question: str
    expected: dict
    got: list[dict]
    reply: str
    status: str  # "pass", "fail" or "error" (the agent did not answer: not counted as wrong)
    why: str = ""


def _names(value) -> list[str] | None:
    """A name or a list of names as a list. None when it is neither."""
    names = [value] if isinstance(value, str) else value
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return None
    return [n for n in names if n]


def load(path: str | Path) -> tuple[str, list[Case]]:
    """The agent's address and the cases from a .toml file."""
    try:
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"File not found: {path}") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path} is not valid TOML: {e}") from None
    cases: list[Case] = []
    for n, raw in enumerate(data.get("case", []), 1):
        name = raw.get("id") or f"case {n}"
        if not raw.get("id") or not raw.get("banglish"):
            raise ConfigError(f"{name}: every case needs an id and a banglish line")
        if any(c.id == raw["id"] for c in cases):
            raise ConfigError(f"{name}: this id is used twice")
        expect = raw.get("expect")
        if not isinstance(expect, dict) or "tool" not in expect:
            raise ConfigError(f'{name}: say what should happen, for example expect = {{ tool = "order_status" }}')
        tools, allow = _names(expect["tool"]), _names(expect.get("allow", []))
        if tools is None or allow is None:
            raise ConfigError(f'{name}: tool and allow must be a name or a list of names, for example tool = ["a", "b"]')
        cases.append(Case(raw["id"], raw["banglish"], raw.get("english", ""), tools, expect.get("args", {}), allow, raw.get("keep", [])))
    if not cases:
        raise ConfigError(f"{path} has no [[case]] in it")
    return data.get("agent", {}).get("url", ""), cases


def questions(cases: list[Case], per_style: int = 3, seed: str = "1", repeat: int = 1) -> list[tuple[Case, str, str]]:
    """Every question to ask, as (case, style, text).

    Each way of typing is asked `per_style` times, English too, so none is judged on fewer answers than the others.
    English and neat Banglish have one line, so that same line is asked again.
    """
    out = []
    for case in cases:
        lines = {"english": [case.english] if case.english else [], "banglish": [case.banglish]}
        seen: set[str] = set()
        for style in STYLES:
            # Two styles can give the same text: use others when there are any
            made = variants(case.banglish, style, per_style * 3, f"{seed}|{case.id}", case.keep)
            lines[style] = ([t for t in made if t not in seen] or made)[:per_style]
            seen.update(lines[style])
        for style, texts in lines.items():
            if texts:
                out += [(case, style, texts[i % len(texts)]) for i in range(per_style)] * repeat
    return out


def ask(url: str, case: Case, style: str, text: str, timeout: float) -> tuple[list[dict], str]:
    """Sends one question. Returns the tools the agent used and its reply."""
    body = json.dumps({"input": text, "locale": "en" if style == "english" else "bn-Latn", "scenarioId": case.id}).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        answer = json.loads(response.read())
    if not isinstance(answer, dict) or not isinstance(answer.get("toolCalls", []), list):
        raise ValueError('the answer must look like {"text": "...", "toolCalls": [{"name": "...", "arguments": {}}]}')
    calls = answer.get("toolCalls", [])
    if not all(isinstance(c, dict) and isinstance(c.get("arguments", {}), dict) for c in calls):
        raise ValueError("every tool call needs a name and arguments")
    return calls, str(answer.get("text", ""))


def _same(a, b) -> bool:
    return str(a).strip().casefold() == str(b).strip().casefold()


def judge(case: Case, calls: list[dict]) -> str:
    """Empty when the agent did the right thing, else what was wrong."""
    names = [str(c.get("name")) for c in calls]
    wanted = " or ".join(case.tools)
    wrong = list(dict.fromkeys(n for n in names if n not in case.tools and n not in case.allow))
    if wrong:  # also when the right tool was used too: the extra action could cancel or pay for something
        return f"used {', '.join(wrong)}, but should " + (f"only use {wanted}" if case.tools else "use no tool")
    if not case.tools:
        return ""
    right = [c for c in calls if c.get("name") in case.tools]
    if not right:
        return f"used only {', '.join(dict.fromkeys(names))}, but should also use {wanted}" if calls else f"did nothing, but should use {wanted}"
    for call in right:
        for key, value in case.args.items():
            got = call.get("arguments", {}).get(key)
            if not _same(got, value):
                return f"{key} was {got!r}, but should be {value!r}"
    return ""


def run(agent: str | Callable, cases: list[Case], per_style: int = 3, seed: str = "1", timeout: float = 60, workers: int = 4,
        repeat: int = 1) -> list[Result]:
    """`agent` is your agent's address, or a function called like `ask` without the address (see models.py)."""
    if isinstance(agent, str) and not agent.startswith(("http://", "https://")):
        raise ConfigError("Give your agent's address, for example url = \"http://localhost:8000/chat\" under [agent]")

    def one(item: tuple[Case, str, str]) -> Result:
        case, style, text = item
        expected = {"tool": case.tools, "args": case.args, "allow": case.allow}
        try:
            calls, reply = ask(agent, case, style, text, timeout) if isinstance(agent, str) else agent(case, style, text, timeout)
        except (OSError, ValueError, http.client.HTTPException) as e:
            return Result(case.id, style, text, expected, [], "", "error", str(e))
        why = judge(case, calls)
        return Result(case.id, style, text, expected, calls, reply, "fail" if why else "pass", why)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        try:
            return list(pool.map(one, questions(cases, per_style, seed, repeat)))
        except BaseException:  # such as a wrong key, or Ctrl+C: don't ask (and pay for) the rest
            pool.shutdown(wait=False, cancel_futures=True)
            raise


def _mean(numbers) -> float | None:
    numbers = [n for n in numbers if n is not None]
    return sum(numbers) / len(numbers) if numbers else None


def by_case(results: list[Result]) -> dict[str, dict[str, float | None]]:
    """{case: {style: share right}}, plus "all banglish": the average of its Banglish styles. None: no answers."""
    rows: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for r in results:
        answers = rows[r.case][r.style]
        if r.status != "error":
            answers.append(r.status == "pass")
    table = {case: {s: _mean(row[s]) for s in ORDER if s in row} for case, row in rows.items()}
    for row in table.values():
        row["all banglish"] = _mean(v for s, v in row.items() if s != "english")
    return table


def likely_range(share: float, cases: int) -> tuple[float, float]:
    """Where the score would probably be with many more questions like these (95% Wilson interval).

    It counts cases, not answers: asking one question in 20 spellings is not the same as asking 20 questions.
    """
    z = 1.96
    middle = (share + z * z / (2 * cases)) / (1 + z * z / cases)
    half = z / (1 + z * z / cases) * math.sqrt(share * (1 - share) / cases + z * z / (4 * cases * cases))
    return max(0.0, middle - half), min(1.0, middle + half)


def scores(results: list[Result]) -> dict[str, dict]:
    """The score of each style, plus "all banglish". Every case counts the same. Errors are counted apart."""
    cases = by_case(results)
    table = {}
    for style in (*ORDER, "all banglish"):
        rows = [r for r in results if r.style == style or (style == "all banglish" and r.style != "english")]
        if not rows:
            continue
        asked = [r for r in rows if r.status != "error"]
        shares = [row[style] for row in cases.values() if row.get(style) is not None]
        share = _mean(shares)
        low, high = likely_range(share, len(shares)) if shares else (None, None)
        table[style] = {"score": share, "low": low, "high": high, "cases": len(shares),
                        "right": sum(r.status == "pass" for r in asked), "asked": len(asked), "errors": len(rows) - len(asked)}
    return table


def gap(results: list[Result]) -> dict | None:
    """Is Banglish harder than English for this agent, or could the difference be luck?

    Compares each case with itself. If typing made no difference, each case's gap could as well have gone the
    other way: `chance` is how often flipping them at random gives a gap this big (a sign-flip test).
    None when no case has both an English and a Banglish answer.
    """
    rows = [(r["english"], r["all banglish"]) for r in by_case(results).values()
            if r.get("english") is not None and r["all banglish"] is not None]
    if not rows:
        return None
    gaps = [e - b for e, b in rows]
    if len(gaps) <= 12:
        flips = list(product((1, -1), repeat=len(gaps)))
    else:
        rng = random.Random(1)
        flips = [[1] * len(gaps)] + [[rng.choice((1, -1)) for _ in gaps] for _ in range(5000)]
    chance = sum(sum(f * g for f, g in zip(flip, gaps)) >= sum(gaps) - 1e-9 for flip in flips) / len(flips)
    return {"english": _mean(e for e, _ in rows), "banglish": _mean(b for _, b in rows), "cases": len(rows),
            "chance": chance, "real": chance < LUCK}


def grouped(results: list[Result]) -> list[dict]:
    """One row for each different question: how often it was asked, how often it failed, and an example of what went wrong."""
    rows: dict[tuple, dict] = {}
    for r in results:
        if r.status == "error":
            continue
        row = rows.setdefault((r.case, r.question), {"result": r, "asked": 0, "failed": 0})
        row["asked"] += 1
        if r.status == "fail":
            row["failed"] += 1
            if row["failed"] == 1:
                row["result"] = r
    return list(rows.values())
