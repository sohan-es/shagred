"""Draws the pictures in the README and the guide from a real run of the demo, so they never show made-up results.

    PYTHONPATH=src python3 tools/draw_readme.py
"""

import random
import re
from html import escape
from importlib.resources import files
from pathlib import Path

from shagred import demo
from shagred.banglish import variants
from shagred.core import load, run, scores

ASSETS = Path(__file__).parent.parent / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
THEMES = {
    "light": {"text": "#1f2328", "muted": "#59636e", "line": "#e4e9ed", "soft": "#e4e9ed"},
    "dark": {"text": "#f0f6fc", "muted": "#9198a1", "line": "#262c36", "soft": "#262c36"},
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


def messy(words, x, y, color, rng):
    """A line of bad typing: every letter has its own size, height and tilt."""
    letters = "".join(f'<tspan font-size="{rng.choice((15, 17, 19, 22))}" dx="{rng.uniform(-.5, 2):.1f}" dy="{{}}" rotate="{rng.randint(-16, 16)}">'
                      f'{escape(ch)}</tspan>' for ch in words)
    heights = [rng.randint(-5, 5) for _ in words]
    steps = [h - before for before, h in zip([0, *heights], heights)]  # dy adds up, so give the change
    return f'<text x="{x}" y="{y}" fill="{color}" text-anchor="end" xml:space="preserve">{letters.format(*steps)}</text>'


def cave(pairs, c):
    """Messy Banglish goes into the logo, clean English comes out."""
    rng, each = random.Random(4), 3.2
    total, share = each * len(pairs), 100 / len(pairs)
    at = lambda part: f"{share * part:.2f}%"  # a moment inside one line's turn
    logo = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", (ASSETS / "icon.svg").read_text(encoding="utf-8").strip())
    style = (f".in,.out{{animation:in {total}s infinite both}}.out{{animation-name:out}}"
             f"@keyframes in{{0%{{opacity:0;transform:none}}{at(.1)}{{opacity:1}}{at(.32)}{{opacity:1;transform:none;animation-timing-function:cubic-bezier(.6,0,.8,.4)}}"
             f"{at(.72)}{{opacity:1;transform:translateX(330px)}}{at(.73)},to{{opacity:0;transform:translateX(330px)}}}}"
             f"@keyframes out{{0%,{at(.6)}{{opacity:0;transform:translateX(-330px)}}{at(.61)}{{opacity:1;transform:translateX(-330px);"
             f"animation-timing-function:cubic-bezier(.1,.7,.3,1)}}{at(1)}{{opacity:1;transform:none}}{at(1.42)}{{opacity:1;transform:none}}{at(1.55)},to{{opacity:0;transform:none}}}}"
             f".logo{{animation:gulp {each}s infinite both;transform-origin:380px 60px}}@keyframes gulp{{0%,52%{{transform:none}}62%{{transform:scale(1.07)}}74%,to{{transform:none}}}}"
             "@media(prefers-reduced-motion:reduce){.in,.out,.logo{animation:none}.in:not(.first),.out:not(.first){display:none}}")
    left = right = ""
    for i, (typed, meant) in enumerate(pairs):
        when = f'class="{{}}{" first" if not i else ""}" style="animation-delay:{i * each:.1f}s"'
        left += f'<g {when.format("in")}>{messy(typed, 318, 66, c["muted"], rng)}</g>'
        right += f'<g {when.format("out")}>{text(442, 66, meant, 18, c["text"], """font-weight="600" """)}</g>'
    body = (f'<style>{style}</style><clipPath id="l"><path d="M0 0H380V120H0z"/></clipPath><clipPath id="r"><path d="M380 0H760V120H380z"/></clipPath>'
            f'<g clip-path="url(#l)">{left}</g><g clip-path="url(#r)">{right}</g>'
            f'<g class="logo"><svg x="338" y="27" width="84" height="67" viewBox="56 96 400 320">{logo}</svg></g>')
    return svg(760, 120, "Messy Banglish goes into the Shagred logo and clean English comes out", body)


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
    # Real lines that Shagred makes (the shortest, so the messiest, of six), each with its English line
    pairs = [(min(variants(c.banglish, "short", 6, "1"), key=len), c.english) for c in cases if c.id in ("order-status", "menu", "cancel-order", "refund")]
    for theme, colors in THEMES.items():
        (ASSETS / f"cave-{theme}.svg").write_text(cave(pairs, colors), encoding="utf-8")
        (ASSETS / f"scores-{theme}.svg").write_text(chart(results, colors), encoding="utf-8")
