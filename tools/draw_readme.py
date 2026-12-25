"""Draws the pictures in the README from a real run of the demo, so they never show made-up results.

    PYTHONPATH=src python3 tools/draw_readme.py
"""

from html import escape
from importlib.resources import files
from pathlib import Path

from shagred import demo
from shagred.core import load, run, scores

ASSETS = Path(__file__).parent.parent / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
THEMES = {
    "light": {"text": "#1f2328", "muted": "#59636e", "line": "#d1d9e0", "card": "#f6f8fa", "good": "#057666", "bad": "#c4432b", "soft": "#e4e9ed"},
    "dark": {"text": "#f0f6fc", "muted": "#9198a1", "line": "#3d444d", "card": "#151b23", "good": "#00e8ba", "bad": "#ff8a70", "soft": "#262c36"},
}
STYLES = {"banglish": "Neat Banglish", "spelling": "Other spelling", "short": "Short, like in chat", "typo": "Typing mistake", "casual": "Casual words"}
MINT = ('<defs><linearGradient id="mint"><stop offset="0" stop-color="#34F8D2"/><stop offset="1" stop-color="#00D9AE"/></linearGradient>'
        '<linearGradient id="deep"><stop offset="0" stop-color="#052522"/><stop offset="1" stop-color="#057666"/></linearGradient></defs>')


def leaf(x, y, w, h, r, extra):
    """The shape from the logo: two round corners and two sharp ones."""
    return (f'<path d="M{x + r} {y}H{x + w - 4}q4 0 4 4V{y + h - r}q0 {r} {-r} {r}H{x + 4}q-4 0 -4 -4V{y + r}q0 {-r} {r} {-r}z" {extra}/>')


def text(x, y, words, size, color, more=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {more}>{escape(words)}</text>'


def svg(width, height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
            f'aria-label="{escape(label)}" font-family="{FONT}">{MINT}{body}</svg>\n')


def idea(results, neat, c):
    """One neat line on the left, the ways people type it on the right, and what the agent understood."""
    rows = [next(r for r in results if r.style == s) for s in STYLES]
    high, gap = 62, 12
    middle = (len(rows) * (high + gap) - gap) / 2 + 1
    body = ""
    for i, r in enumerate(rows):
        y = i * (high + gap) + 1
        good = r.status == "pass"
        body += f'<path d="M286 {middle}C340 {middle} 336 {y + high / 2} 390 {y + high / 2}" fill="none" stroke="{c["good"] if good else c["line"]}" stroke-width="2"/>'
        body += leaf(390, y, 449, high, 22, f'fill="{c["card"]}" stroke="{c["line"]}"')
        body += text(414, y + 24, STYLES[r.style], 13, c["muted"]) + text(414, y + 47, r.question, 18, c["text"], 'font-weight="500"')
        x, m, color = 806, y + high / 2, c["good"] if good else c["bad"]
        mark = f"M{x - 7} {m}l5 5 9 -10" if good else f"M{x - 6} {m - 6}l12 12M{x + 6} {m - 6}l-12 12"
        body += f'<path d="{mark}" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    body += leaf(1, middle - 38, 285, 76, 30, 'fill="url(#deep)"')
    body += text(27, middle - 9, "You write one line", 13, "#9ff3df") + text(27, middle + 17, neat, 18, "#ffffff", 'font-weight="600"')
    return svg(840, len(rows) * (high + gap) - gap + 2, "One neat Banglish line, typed in five ways, and which ones the demo agent understood", body)


def chart(results, c):
    table, names = scores(results), {"english": "English"} | STYLES
    body = ""
    for i, (style, name) in enumerate(names.items()):
        y, share = i * 44, table[style]["score"]
        body += text(0, y + 25, name, 17, c["text"])
        body += leaf(200, y + 9, 540, 22, 11, f'fill="{c["soft"]}"')
        if share:
            body += leaf(200, y + 9, max(26, 540 * share), 22, 11, 'fill="url(#mint)"')
        body += text(840, y + 26, f"{100 * share:.0f}%", 18, c["text"], 'text-anchor="end" font-weight="600"')
    label = "Demo scores: " + ", ".join(f"{n} {100 * table[s]['score']:.0f}%" for s, n in names.items())
    return svg(840, len(names) * 44 - 4, label, body)


if __name__ == "__main__":
    _, cases = load(files("shagred") / "food.toml")
    with demo.server() as url:
        results = run(url, cases)
    first = [r for r in results if r.case == cases[0].id]
    for theme, colors in THEMES.items():
        (ASSETS / f"idea-{theme}.svg").write_text(idea(first, cases[0].banglish, colors), encoding="utf-8")
        (ASSETS / f"scores-{theme}.svg").write_text(chart(results, colors), encoding="utf-8")
