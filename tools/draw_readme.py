"""Draws the pictures in the README and the guide from a real run of the demo, so they never show made-up results.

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
    "light": {"text": "#1f2328", "muted": "#59636e", "line": "#e4e9ed", "good": "#057666", "bad": "#c4432b", "soft": "#e4e9ed"},
    "dark": {"text": "#f0f6fc", "muted": "#9198a1", "line": "#262c36", "good": "#00e8ba", "bad": "#ff8a70", "soft": "#262c36"},
}
STYLES = {"banglish": "Neat Banglish", "spelling": "Other spelling", "short": "Short, like in chat", "typo": "Typing mistake", "casual": "Casual words"}
MINT = ('<defs><linearGradient id="mint"><stop offset="0" stop-color="#34F8D2"/><stop offset="1" stop-color="#00D9AE"/></linearGradient></defs>')


def leaf(x, y, w, h, r, extra):
    """The shape from the logo: two round corners and two sharp ones."""
    return (f'<path d="M{x + r} {y}H{x + w - 4}q4 0 4 4V{y + h - r}q0 {r} {-r} {r}H{x + 4}q-4 0 -4 -4V{y + r}q0 {-r} {r} {-r}z" {extra}/>')


def text(x, y, words, size, color, more=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {more}>{escape(words)}</text>'


def svg(width, height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
            f'aria-label="{escape(label)}" font-family="{FONT}">{MINT}{body}</svg>\n')


def idea(results, c):
    """One question typed in five ways, and which ones the demo agent understood."""
    body, high = "", 46
    for i, style in enumerate(STYLES):
        r = next(r for r in results if r.style == style)
        y, good = i * high, r.status == "pass"
        if i:
            body += f'<path d="M0 {y}H640" stroke="{c["line"]}"/>'
        body += text(0, y + 29, STYLES[style], 14, c["muted"]) + text(190, y + 29, r.question, 16, c["text"])
        m, color = y + high / 2, c["good"] if good else c["bad"]
        mark = f"M622 {m}l4 4 8 -9" if good else f"M623 {m - 5}l10 10M633 {m - 5}l-10 10"
        body += f'<path d="{mark}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    return svg(640, high * len(STYLES), "One question typed in five ways, and which ones the demo agent understood", body)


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
        (ASSETS / f"idea-{theme}.svg").write_text(idea(first, colors), encoding="utf-8")
        (ASSETS / f"scores-{theme}.svg").write_text(chart(results, colors), encoding="utf-8")
