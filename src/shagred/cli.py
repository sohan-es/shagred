"""The `shagred` command."""

from __future__ import annotations

import argparse
import math
import sys
from datetime import date
from importlib.resources import files
from pathlib import Path

from . import __version__, demo, report
from .core import ConfigError, load, load_function, questions, run, scores
from .models import Model, load_app


def _finish(results, out: str, title: str, min_score: int | None, about: dict | None = None) -> int:
    page = report.save(results, out, title, about)
    print(report.table(results))
    answered = any(r.status != "error" for r in results)
    if answered:
        print(f"\n{report.verdict(results)}")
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
    if not answered:
        first = next((r.why for r in results if r.status == "error"), "")
        print(f"\nThe agent answered nothing. Is it running? ({first})", file=sys.stderr)
        return 2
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
    p = commands.add_parser("run", parents=[options, asking, saving], help="ask your agent and score it")
    p.add_argument("file")
    p.add_argument("--url", help="your agent's address, instead of the one in the file")
    p.add_argument("--model", metavar="COMPANY/NAME", help="ask an AI model directly instead of your agent. This can cost money")
    p.add_argument("--per-minute", type=_count, default=0, metavar="N", help="with --model: ask at most N questions a minute, for free keys")
    p.add_argument("--timeout", type=float, default=60, metavar="SECONDS")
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
        agent, about = args.url or url, {"seed": args.seed, "date": date.today().isoformat()}
        if args.model:
            agent = Model(args.model, *load_app(args.file, cases), args.url or "", per_minute=args.per_minute)
            about["model"] = args.model
            count = len(questions(cases, args.per_style, args.seed, args.repeat))
            print(f"Asking {args.model} {count} questions" + (f", about {math.ceil(count / args.per_minute)} minutes" if args.per_minute else "")
                  + "\n", flush=True)
        elif not args.url:
            agent = load_function(args.file) or agent
        results = run(agent, cases, args.per_style, args.seed, args.timeout, args.workers, args.repeat)
        if args.model:
            about["tokens"] = agent.tokens
            print(f"Used {agent.tokens['in']:,} tokens in and {agent.tokens['out']:,} tokens out\n")
        return _finish(results, args.out, f"Shagred: {args.model or Path(args.file).stem}", args.min_score, about)
    except ConfigError as e:
        print(f"shagred: {e}", file=sys.stderr)
        return 2
