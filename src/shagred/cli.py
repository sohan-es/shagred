"""The `shagred` command."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import tomllib
from datetime import date
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__, demo, report
from .core import NO_ANSWER, Case, ConfigError, load, load_function, mistake, questions, reach, run, scores
from .models import Model, load_app
from .saved import Saved


def _finish(results, out: str, title: str, min_score: int | None, about: dict | None = None) -> int:
    answered = any(r.status != "error" for r in results)
    if not answered:  # and the last report stays
        print(f"The agent answered nothing. Is it running? ({next((r.why for r in results), '')})", file=sys.stderr)
        return 2
    since = report.since(out, results, about or {})
    page = report.save(results, out, title, about)
    print(report.table(results))
    print(f"\n{report.verdict(results)}")
    if since:
        print(since)
    missed = report.failures(results)
    if missed:
        print("\nThe wrong answers:")
        for kind, (english, banglish) in report.mistakes(results).items():
            print(f"  {kind}: {banglish} in Banglish, {english} in English")
        print("\nNot understood, for example:")
        for g in missed[:5]:
            print(f"  {g['result'].question}\n      {g['result'].why}")
    mixed = sum(g["failed"] < g["asked"] for g in missed)
    if mixed:
        print(f"\nThe agent changed its answer on {mixed} question{'s' if mixed > 1 else ''}: right one time, wrong another time.")
    print(f"\nFull report: {page.resolve()}")
    if min_score is not None:
        total = scores(results)["all banglish"]
        # An agent that crashes on hard questions must not pass because those are left out of the score
        if any(r.status == "error" for r in results):
            print("\nFailed: some questions were not answered.", file=sys.stderr)
            return 1
        if 100 * total["score"] < min_score - 1e-9:
            print(f"\nFailed: Banglish scored {100 * total['score']:.1f}%, the lowest allowed is {min_score}%.", file=sys.stderr)
            return 1
    return 0


class Progress:
    """Says how far the test is: on one line that changes, or in a log ten times."""

    def __init__(self, count: int):
        self.count, self.done, self.start, self.live = count, 0, time.monotonic(), sys.stderr.isatty()

    def add(self) -> None:
        self.done += 1
        seconds = (time.monotonic() - self.start) / self.done * (self.count - self.done)
        left = "" if self.done < 10 or seconds < 5 else f", about {seconds:.0f} seconds left" if seconds < 90 else f", about {seconds / 60:.0f} minutes left"
        line = f"  {self.done} of {self.count} answered{left}"
        if self.live:
            print(f"\r{line:<60}", end="" if self.done < self.count else "\n", file=sys.stderr, flush=True)
        elif self.count >= 50 and self.done * 10 // self.count > (self.done - 1) * 10 // self.count:
            print(line, file=sys.stderr, flush=True)


def _connect(args, url: str, cases: list[Case]) -> tuple:
    """The agent to ask, and its name. The name goes into the report, so it has no password or key from an address."""
    if args.model:
        return Model(args.model, *load_app(args.file, cases), args.url or "", per_minute=getattr(args, "per_minute", 0)), args.model
    if not args.url and (function := load_function(args.file)):
        return function, tomllib.loads(Path(args.file).read_text(encoding="utf-8"))["agent"]["python"]
    place = urlsplit(args.url or url)
    return reach(args.url or url), f"{place.scheme}://{place.netloc.rpartition('@')[2]}{place.path}"


def _check(args, url: str, cases: list[Case]) -> int:
    """Asks one question and shows everything that came back."""
    agent, name = _connect(args, url, cases)
    case = next((c for c in cases if c.tools), cases[0])
    print(f"Asking {name}: {case.banglish}\n", flush=True)
    try:
        calls, reply = agent(case, "banglish", case.banglish, args.timeout)
    except NO_ANSWER as e:
        raise ConfigError(f"no usable answer: {e}") from None
    for call in calls:
        print(f"Tool   {call.get('name')} {json.dumps(call.get('arguments', {}), ensure_ascii=False, default=str)}")
    why = mistake(case, calls)[1]
    print(("" if calls else "Tool   none\n") + f"Reply  {reply or 'none'}\n\nThe connection works. The answer is " + (f"wrong: {why}." if why else "right."))
    print(f"Now ask everything: shagred run {args.file}")
    return 0


def _count(text: str) -> int:
    n = int(text)
    if n < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return n


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shagred", description="Test if your AI understands how people really type.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--per-style", type=_count, default=3, metavar="N", help="times to ask each question in each way of typing (default 3)")
    options.add_argument("--seed", default="1", help="another seed gives other spellings (default 1)")
    asking = argparse.ArgumentParser(add_help=False)
    asking.add_argument("--repeat", type=_count, default=1, metavar="N", help="ask everything N times, to see if the answers change (default 1)")
    saving = argparse.ArgumentParser(add_help=False)
    saving.add_argument("--out", default="shagred-report", metavar="FOLDER", help="where to save the report")
    saving.add_argument("--min-score", type=int, metavar="PERCENT", help="exit with an error below this Banglish score (for CI)")

    commands.add_parser("demo", parents=[options, asking, saving], help="try it with a pretend food app: no AI, no key")
    p = commands.add_parser("init", help="make a test file to start from")
    p.add_argument("file", nargs="?", default="shagred.toml")
    p = commands.add_parser("make", parents=[options], help="only show the questions, ask nothing")
    p.add_argument("file")
    agent = argparse.ArgumentParser(add_help=False)
    agent.add_argument("file")
    agent.add_argument("--url", help="your agent's address, instead of the one in the file")
    agent.add_argument("--model", metavar="COMPANY/NAME", help="ask an AI model directly instead of your agent. This can cost money")
    agent.add_argument("--timeout", type=float, default=60, metavar="SECONDS")
    commands.add_parser("check", parents=[agent], help="ask your agent one question, to see if the connection works")
    p = commands.add_parser("run", parents=[agent, options, asking, saving], help="ask your agent and score it")
    p.add_argument("--resume", action="store_true", help="go on with a test that stopped, and ask only what has no answer yet")
    p.add_argument("--per-minute", type=_count, default=0, metavar="N", help="with --model: ask at most N questions a minute, for free keys")
    p.add_argument("--workers", type=int, default=4, metavar="N", help="questions asked at the same time (default 4)")
    args = parser.parse_args(argv)
    example = files("shagred") / "food.toml"

    try:
        if args.command == "init":
            target = Path(args.file)
            if target.exists():
                raise ConfigError(f"{target} already exists, so it was left alone")
            target.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"Made {target}. Put your own questions in it, then: shagred run {target}")
            return 0
        if args.command == "demo":
            _, cases = load(str(example))
            print("Pretend food app (not a real AI, so this score is only an example)\n")
            with demo.server() as url:
                results = run(url, cases, args.per_style, args.seed, repeat=args.repeat)
            return _finish(results, args.out, "Shagred demo: pretend food app", args.min_score)
        url, cases = load(args.file)
        if args.command == "make":
            lines = [f"{case.id}\t{style}\t{text}" for case, style, text in questions(cases, args.per_style, args.seed)]
            print("\n".join(dict.fromkeys(lines)))  # each line once
            return 0
        if args.command == "check":
            return _check(args, url, cases)
        agent, name = _connect(args, url, cases)
        saved = Saved(args.out, {"file": Path(args.file).name, "agent": name}, args.resume)
        about = saved.about | {"seed": args.seed, "date": date.today().isoformat()} | ({"model": args.model} if args.model else {})
        count = len(questions(cases, args.per_style, args.seed, args.repeat))
        if saved.waiting:
            print(f"An unfinished test with {saved.waiting} answers is here. This one replaces it. To go on with it, press Ctrl+C and add --resume\n")
        print(f"Asking {name} {count} questions" + (f", {len(saved.done)} already answered" if saved.done else "")
              + (f", about {math.ceil((count - len(saved.done)) / args.per_minute)} minutes" if args.model and args.per_minute else "") + "\n", flush=True)
        progress = Progress(max(0, count - len(saved.done)))

        def each(result):
            saved.add(result)
            progress.add()

        try:
            results = run(agent, cases, args.per_style, args.seed, args.timeout, args.workers, args.repeat, saved.done, each)
        except KeyboardInterrupt:
            print(f"\nStopped. {saved.count} answers are saved. To go on, use the same command with --resume", file=sys.stderr, flush=True)
            os._exit(130)  # don't wait for the questions that are still open
        except ConfigError as e:  # such as no money left
            raise ConfigError(f"{e}\n{saved.count} answers are saved. To go on, use the same command with --resume" if saved.count else str(e)) from None
        finally:
            saved.close(finished=False)
        saved.close(finished=all(r.status != "error" for r in results))
        if args.model:
            about["tokens"] = agent.tokens
            print(f"Used {agent.tokens['in']:,} tokens in and {agent.tokens['out']:,} tokens out\n")
        code = _finish(results, args.out, f"Shagred: {args.model or Path(args.file).stem}", args.min_score, about)
        if saved.count and saved.path.exists():
            print(f"\n{sum(r.status == 'error' for r in results)} questions have no answer. To ask only those, use the same command with --resume", file=sys.stderr)
        return code
    except ConfigError as e:
        print(f"shagred: {e}", file=sys.stderr)
        return 2
