"""Shows the results: a table in the terminal, a web page, and files for later use."""

from __future__ import annotations

import json
from dataclasses import asdict
from html import escape
from pathlib import Path

from .core import KINDS, Result, by_case, change, gap, grouped, scores

LABELS = {
    "english": "English",
    "banglish": "Banglish, neat",
    "spelling": "Banglish, other spellings",
    "short": "Banglish, short like in chat",
    "typo": "Banglish, typing mistakes",
    "casual": "Banglish, casual words added",
    "all banglish": "All Banglish",
}


def percent(share: float | None) -> str:
    return "-" if share is None else f"{100 * share:.0f}%"


def _range(s: dict) -> str:
    return "-" if s["low"] is None else f"{100 * s['low']:.0f}-{100 * s['high']:.0f}%"


def verdict(results: list[Result]) -> str:
    """What the numbers allow us to say about English against Banglish."""
    g = gap(results)
    if g is None:
        return "To see if Banglish is harder than English for your agent, add an english line to your cases."
    both = f"English {percent(g['english'])}, Banglish {percent(g['banglish'])}, on {g['cases']} case{'s' if g['cases'] > 1 else ''}"
    if g["real"]:
        return f"Banglish is harder for this agent ({both}). This is unlikely to be luck."
    if g["english"] - g["banglish"] > 1e-9:
        return f"Banglish scored lower ({both}), but this could still be luck. Add more cases to be sure."
    return f"Banglish did not score lower ({both})." + (" Add more cases to be sure." if g["cases"] < 20 else "")


def since(folder: str | Path, results: list[Result], about: dict) -> str:
    """How the score changed since the last report in this folder. Empty when that was about another test file."""
    try:
        last = json.loads((Path(folder) / "results.json").read_text(encoding="utf-8"))
        same = "file" in about and last["about"].get("file") == about["file"]
        c = change(last["cases"], results) if same else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""
    if not c:
        return ""
    other = f", with {last['about'].get('agent')}" if last["about"].get("agent") != about.get("agent") else ""
    line = f"Last time ({last['about'].get('date')}{other}): Banglish {percent(c['before'])}. Now: {percent(c['now'])}."
    if not c["better"] and not c["worse"]:
        return f"{line} Nothing changed."
    return (f"{line} {c['better']} of {c['cases']} cases got better, {c['worse']} got worse. "
            + ("This is unlikely to be luck." if c["real"] else "This could still be luck."))


def _again(all_scores: dict) -> bool:
    """Was each case asked more than once? Then "right every time" says more than the score."""
    return any(s["asked"] > s["cases"] for style, s in all_scores.items() if style != "all banglish")


def mistakes(results: list[Result]) -> dict[str, tuple[int, int]]:
    """{kind: (wrong English answers, wrong Banglish answers)}, for the kinds that happened."""
    found = {}
    for kind, label in KINDS.items():
        english = [r.style == "english" for r in results if r.kind == kind]
        if english:
            found[label] = (sum(english), len(english) - sum(english))
    return found


def table(results: list[Result]) -> str:
    every = scores(results)
    again = _again(every)
    lines = [f"{'How people type':<32}{'Right':>10}{'Score':>8}{'Likely range':>15}" + (f"{'Right every time':>19}" if again else "")]
    for style, s in every.items():
        errors = f"   ({s['errors']} not answered)" if s["errors"] else ""
        lines.append(f"{LABELS[style]:<32}{s['right']:>5}/{s['asked']:<4}{percent(s['score']):>8}{_range(s):>15}" + (f"{percent(s['always']):>19}" if again else "") + errors)
    return "\n".join(lines)


def failures(results: list[Result]) -> list[dict]:
    """Each question that failed at least once, the ones that always fail first."""
    return sorted((g for g in grouped(results) if g["failed"]), key=lambda g: -g["failed"] / g["asked"])


def _often(g: dict) -> str:
    return f"failed {g['failed']} of {g['asked']} times" if g["asked"] > 1 else ""


def page(results: list[Result], title: str) -> str:
    every = scores(results)
    again = _again(every)
    rows = ["<tr><th>How people type</th><th></th><th class=n>Score</th><th class=n>Likely range</th><th class=n>Right</th>"
            + ("<th class=n>Right every time</th>" if again else "") + "</tr>"]
    for style, s in every.items():
        bar = f'<div class="bar"><i style="width:{100 * (s["score"] or 0):.0f}%"></i></div>'
        rows.append(f"<tr{' class=total' if style == 'all banglish' else ''}><td>{LABELS[style]}</td><td>{bar}</td>"
                    f"<td class=n>{percent(s['score'])}</td><td class=n>{_range(s)}</td><td class=n>{s['right']} of {s['asked']}</td>"
                    + (f"<td class=n>{percent(s['always'])}</td>" if again else "") + "</tr>")
    cases = sorted(by_case(results).items(), key=lambda c: (c[1]["all banglish"] is None, c[1]["all banglish"]))
    case_rows = "".join(f"<tr><td>{escape(name)}</td><td class=n>{percent(row.get('english'))}</td>"
                        f"<td class=n>{percent(row['all banglish'])}</td></tr>" for name, row in cases)
    bad = failures(results)
    errors = [r for r in results if r.status == "error"]
    english = {}
    for r in results:
        if r.style == "english" and r.status != "error":
            english.setdefault(r.case, r)

    def calls(data: dict | list[dict]) -> str:
        return f"<pre>{escape(json.dumps(data, ensure_ascii=False, indent=2, default=str))}</pre>"

    def line(r: Result, often: str = "") -> str:
        about = " · ".join(filter(None, (escape(r.case), LABELS[r.style], often)))
        details = ""
        if r.status == "fail":
            details = ("<details><summary>Show tool calls</summary>"
                       f"<b>Expected calls</b>{calls(r.expected)}<b>Actual calls</b>{calls(r.got)}")
            example = english.get(r.case)
            if r.style != "english" and example is not None:
                mark = "right" if example.status == "pass" else "wrong"
                details += f"<p><b>English example ({mark})</b><br>{escape(example.question)}</p>{calls(example.got)}"
            details += "</details>"
        return f"<tr><td><b>{escape(r.question)}</b><br><small>{about}</small></td><td>{escape(r.why)}{details}</td></tr>"

    wrong = mistakes(results)
    kinds = ("<h2>Kinds of mistakes</h2><div class=scroll><table><tr><th>The AI...</th><th class=n>English</th><th class=n>Banglish</th></tr>"
             + "".join(f"<tr><td>{k}</td><td class=n>{e}</td><td class=n>{b}</td></tr>" for k, (e, b) in wrong.items())
             + "</table></div>") if wrong else ""
    missed = f"<h2>Not understood ({len(bad)})</h2>" + (
        f"<div class=scroll><table><tr><th>Question</th><th>What happened</th></tr>"
        f"{''.join(line(g['result'], _often(g)) for g in bad)}</table></div>" if bad
        else "<p>Every answered question was understood.</p>")
    unanswered = (f"<h2>Not answered ({len(errors)})</h2><p>The agent gave no usable answer. These are not in the score.</p>"
                  f"<div class=scroll><table>{''.join(map(line, errors))}</table></div>") if errors else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<style>
:root {{ color-scheme: light dark; --line: #8884; --fill: #0b7a75; }}
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 860px; margin: 0 auto; padding: 32px 16px; }}
h1 {{ margin: 0 0 4px; }} h2 {{ margin-top: 40px; }}
table {{ width: 100%; border-collapse: collapse; }}
td, th {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }}
.n {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
.bar {{ min-width: 90px; height: 12px; margin-top: 6px; background: var(--line); border-radius: 6px; overflow: hidden; }}
.bar i {{ display: block; height: 100%; background: var(--fill); }}
th.n {{ text-align: right; }} .verdict {{ font-size: 1.15em; font-weight: 600; margin: 24px 0; }}
.total td {{ font-weight: 600; }} .scroll {{ overflow-x: auto; }}
details pre {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
</style></head><body>
<h1>{escape(title)}</h1><p>Does the AI understand how people really type?</p>
<p class=verdict>{escape(verdict(results))}</p>
<div class=scroll><table>{''.join(rows)}</table></div>
<p><small>Every case counts the same. The likely range is where the score would probably be with many more cases like these: more cases make it narrower.</small></p>
{kinds}<h2>Case by case</h2>
<div class=scroll><table><tr><th>Case</th><th class=n>English</th><th class=n>Banglish</th></tr>{case_rows}</table></div>
{missed}{unanswered}
</body></html>
"""


def save(results: list[Result], folder: str | Path, title: str, about: dict | None = None) -> Path:
    """report.html to read, results.json with everything, failures.jsonl to fix or train with."""
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.html").write_text(page(results, title), encoding="utf-8")
    everything = {"about": about or {}, "scores": scores(results), "gap": gap(results), "cases": by_case(results), "results": [asdict(r) for r in results]}
    (out / "results.json").write_text(json.dumps(everything, ensure_ascii=False, indent=1), encoding="utf-8")
    failed = [{"input": g["result"].question, "expected": g["result"].expected, "got": g["result"].got, "style": g["result"].style,
               "case": g["result"].case, "failed": g["failed"], "asked": g["asked"]} for g in failures(results)]
    (out / "failures.jsonl").write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in failed), encoding="utf-8")
    return out / "report.html"
