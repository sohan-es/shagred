"""Reads the test file, asks the agent every question, and marks the answers."""

from __future__ import annotations

import asyncio
import http.client
import importlib.util
import inspect
import json
import math
import random
import sys
import threading
import tomllib
import urllib.request
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from functools import partial
from itertools import product
from pathlib import Path

from .banglish import STYLES, variants

ORDER = ("english", "banglish", *STYLES)

# A gap is called real below this chance. Stricter than the usual 0.05: with simulated agents that were equally good in
# both languages, 0.05 gave up to 11% false alarms, and 0.02 gave up to 7%. It takes at least 6 cases to get below it.
LUCK = 0.02

# These many cases are tried first. When none of them gets an answer, the agent is probably off: don't ask the rest
TRIED_FIRST = 5
NO_ANSWER = (OSError, ValueError, http.client.HTTPException)


# The kinds of mistakes, the worst first: the first two can cost the user money
KINDS = {"extra": "did something the user did not ask for", "detail": "right action, but a wrong detail",
         "missed": "did nothing, or only a part"}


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
    also: list[tuple[list[str], dict]] = field(default_factory=list)  # more (tools, args) the same message asks for

    @property
    def actions(self) -> list[tuple[list[str], dict]]:
        return [(self.tools, self.args), *self.also] if self.tools else []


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
    kind: str = ""  # of mistake, a name from KINDS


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
        also = expect.get("also", [])
        also = [also] if isinstance(also, dict) else also
        if not isinstance(also, list) or not all(isinstance(a, dict) and _names(a.get("tool")) for a in also) or (also and not tools):
            raise ConfigError(f'{name}: write the second action like the first, for example also = {{ tool = "order_status" }}')
        cases.append(Case(raw["id"], raw["banglish"], raw.get("english", ""), tools, expect.get("args", {}), allow, raw.get("keep", []),
                          [(_names(a["tool"]), a.get("args", {})) for a in also]))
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
        return _read(json.loads(response.read()))


def _read(answer) -> tuple[list[dict], str]:
    """The tools and the reply in an agent's answer."""
    if not isinstance(answer, dict) or not isinstance(answer.get("toolCalls", []), list):
        raise ValueError('the answer must look like {"text": "...", "toolCalls": [{"name": "...", "arguments": {}}]}')
    calls = []
    for call in answer.get("toolCalls", []):
        if isinstance(call, dict) and isinstance(call.get("arguments"), str):  # many AIs give the arguments as text
            call = call | {"arguments": json.loads(call["arguments"] or "{}")}
        if not isinstance(call, dict) or not isinstance(call.get("arguments", {}), dict):
            raise ValueError("every tool call needs a name and arguments")
        calls.append(call)
    return calls, str(answer.get("text", ""))


def load_function(path: str | Path) -> Callable | None:
    """The agent as a Python function, from python = "my_agent.py:answer" under [agent]. None when the file has no such line.

    The function gets the message and gives back the same as an agent with an address: {"text": "...", "toolCalls": [...]}.
    It can be an async function too.
    """
    place = tomllib.loads(Path(path).read_text(encoding="utf-8")).get("agent", {}).get("python", "")
    if not place:
        return None
    file, _, name = str(place).rpartition(":")
    target = (Path(path).parent / file).resolve()
    if not file or not target.is_file():
        raise ConfigError(f'python = "{place}": no such file. Write it like "my_agent.py:answer", next to {path}')
    sys.path.insert(0, str(target.parent))  # so it can import the files next to it
    spec = importlib.util.spec_from_file_location(f"shagred_agent_{target.stem}", target)  # so json.py can't hide the real json
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as e:
        raise ConfigError(f"{file} could not start: {type(e).__name__}: {e}") from e
    function = getattr(module, name, None)
    if not callable(function):
        raise ConfigError(f"{file} has no function called {name}")

    loop = asyncio.new_event_loop()  # one for all questions, because an async client can't move to another
    threading.Thread(target=loop.run_forever, daemon=True).start()

    async def finish(answer, timeout: float):
        return await asyncio.wait_for(answer, timeout)

    def agent(case: Case, style: str, text: str, timeout: float) -> tuple[list[dict], str]:
        try:
            answer = function(text)
            if inspect.isawaitable(answer):
                answer = asyncio.run_coroutine_threadsafe(finish(answer, timeout), loop).result()
            return _read(answer)
        except TimeoutError:
            raise ValueError(f"no answer in {timeout:g} seconds") from None
        except Exception as e:  # one crash is one unanswered question, not the end of the test
            raise ValueError(f"{type(e).__name__}: {e}") from e

    return agent


def _same(a, b) -> bool:
    return str(a).strip().casefold() == str(b).strip().casefold()


def judge(case: Case, calls: list[dict]) -> str:
    """Empty when the agent did the right thing, else what was wrong."""
    return mistake(case, calls)[1]


def mistake(case: Case, calls: list[dict]) -> tuple[str, str]:
    """The kind of mistake (a name from KINDS) and what was wrong. Both are empty when the agent did the right thing."""
    actions = case.actions
    names = [str(c.get("name")) for c in calls]
    known = [n for tools, _ in actions for n in tools]
    wanted = " and ".join(dict.fromkeys(" or ".join(tools) for tools, _ in actions))
    wrong = list(dict.fromkeys(n for n in names if n not in known and n not in case.allow))
    if wrong:  # also when the right tool was used too: the extra action could cancel or pay for something
        return "extra", f"used {', '.join(wrong)}, but should " + (f"only use {wanted}" if actions else "use no tool")
    if not actions:
        return "", ""
    if not any(n in known for n in names):
        return "missed", (f"used only {', '.join(dict.fromkeys(names))}, but should also use {wanted}" if calls
                          else f"did nothing, but should use {wanted}")

    def problem(call: dict, args: dict) -> str:
        for key, value in args.items():
            got = call.get("arguments", {}).get(key)
            if not _same(got, value):
                return f"{key} was {got!r}, but should be {value!r}"
        return ""

    for call, name in zip(calls, names):  # nothing extra: every call is one of the actions
        problems = [problem(call, args) for tools, args in actions if name in tools]
        if problems and all(problems):
            return "detail", " or ".join(problems)
    for tools, args in actions:  # nothing forgotten
        if not any(name in tools and not problem(call, args) for call, name in zip(calls, names)):
            details = ", ".join(f"{k} {v}" for k, v in args.items())
            return "missed", f"did only a part: {' or '.join(tools)}{f' ({details})' if details else ''} is missing"
    for tools, args in actions:  # nothing done twice: a second transfer is real money
        done = Counter(json.dumps({} if args else call.get("arguments", {}), sort_keys=True, default=str)
                       for call, name in zip(calls, names) if name in tools and name not in case.allow and not problem(call, args))
        times = max(done.values(), default=0)
        if times > actions.count((tools, args)):
            return "extra", f"used {' or '.join(tools)} {times} times for one request"
    return "", ""


def reach(agent: str | Callable) -> Callable:
    """The agent as something to call, also when it is an address."""
    if not isinstance(agent, str):
        return agent
    if not agent.startswith(("http://", "https://")):
        raise ConfigError("Say how to reach your agent under [agent]: url = \"http://localhost:8000/chat\" or python = \"my_agent.py:answer\"")
    return partial(ask, agent)


def run(agent: str | Callable, cases: list[Case], per_style: int = 3, seed: str = "1", timeout: float = 60, workers: int = 4,
        repeat: int = 1, done: Iterable[dict] = (), each: Callable[[Result], None] | None = None) -> list[Result]:
    """`agent` is your agent's address, or a function called like `ask` without the address (see models.py).

    `done` has answers from before, as saved.py keeps them: those questions are not asked again.
    `each` is called with every new result. When the agent answers none of the first few questions, the rest is not asked.
    """
    agent = reach(agent)

    def one(case: Case, style: str, text: str, before: dict | None = None, problem: str = "") -> Result:
        expected = {"tool": case.tools, "args": case.args, "allow": case.allow}
        if case.also:
            expected["also"] = [{"tool": tools, "args": args} for tools, args in case.also]
        try:
            if problem:
                raise ValueError(problem)
            if before:
                calls, reply = before["got"], before["reply"]
            else:
                calls, reply = agent(case, style, text, timeout)
        except NO_ANSWER as e:
            return Result(case.id, style, text, expected, [], "", "error", str(e))
        kind, why = mistake(case, calls)
        return Result(case.id, style, text, expected, calls, reply, "fail" if why else "pass", why, kind)

    items, results, earlier = questions(cases, per_style, seed, repeat), {}, defaultdict(list)
    for answer in done:
        earlier[answer["case"], answer["style"], answer["question"]].append(answer)
    for n, (case, style, text) in enumerate(items):
        if earlier[case.id, style, text]:
            results[n] = one(case, style, text, earlier[case.id, style, text].pop())
    left = [n for n in range(len(items)) if n not in results]
    first = list({items[n][0].id: n for n in reversed(left)}.values())[-TRIED_FIRST:]

    pool = ThreadPoolExecutor(max_workers=max(1, workers))
    try:
        for part in (first, [n for n in left if n not in first]):
            if part is not first and first and all(results[n].status == "error" for n in first):
                why = f"not asked, because the agent did not answer: {results[first[0]].why}"
                results |= {n: one(*items[n], problem=why) for n in part}
                break
            asked = {pool.submit(one, *items[n]): n for n in part}
            for answer in as_completed(asked):
                results[asked[answer]] = answer.result()
                if each:
                    each(answer.result())
    finally:  # after a wrong key or Ctrl+C: don't ask (and pay for) the rest, and don't wait for the open ones
        pool.shutdown(wait=False, cancel_futures=True)
    return [results[n] for n in range(len(items))]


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
    """The score of each style, plus "all banglish". Every case counts the same. Errors are counted apart.

    `always` is the share of cases that were right every time they were asked.
    """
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
        table[style] = {"score": share, "always": _mean(s == 1 for s in shares), "low": low, "high": high, "cases": len(shares),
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
    chance = _chance([e - b for e, b in rows])
    return {"english": _mean(e for e, _ in rows), "banglish": _mean(b for _, b in rows), "cases": len(rows),
            "chance": chance, "real": chance < LUCK}


def _chance(gaps: list[float]) -> float:
    """How often flipping the gaps at random gives a sum at least this big."""
    if len(gaps) <= 12:
        flips = list(product((1, -1), repeat=len(gaps)))
    else:
        rng = random.Random(1)
        flips = [[1] * len(gaps)] + [[rng.choice((1, -1)) for _ in gaps] for _ in range(5000)]
    return sum(sum(f * g for f, g in zip(flip, gaps)) >= sum(gaps) - 1e-9 for flip in flips) / len(flips)


def change(before: dict[str, dict], results: list[Result]) -> dict | None:
    """Did the agent get better in Banglish since an earlier test? `before` is what `by_case` gave then.

    Compares only the cases that are in both tests. None when there are none.
    """
    rows = [(before[case].get("all banglish"), row["all banglish"]) for case, row in by_case(results).items() if case in before]
    rows = [(old, new) for old, new in rows if old is not None and new is not None]
    if not rows:
        return None
    gaps = [new - old for old, new in rows]
    chance = min(1.0, 2 * _chance([-g for g in gaps] if sum(gaps) < 0 else gaps))  # it could go both ways
    return {"before": _mean(old for old, _ in rows), "now": _mean(new for _, new in rows), "cases": len(rows),
            "better": sum(g > 1e-9 for g in gaps), "worse": sum(g < -1e-9 for g in gaps), "chance": chance, "real": chance < LUCK}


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
