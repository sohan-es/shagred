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
    "light": {"text": "#1f2328", "muted": "#59636e", "line": "#e4e9ed", "soft": "#e4e9ed", "card": "#f5faf9", "edge": "#dde8e5"},
    "dark": {"text": "#f0f6fc", "muted": "#9198a1", "line": "#262c36", "soft": "#262c36", "card": "#0a1614", "edge": "#1b2b28"},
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


# The letters of the logo, and the rest of the alphabet drawn the same way: (path, width). Small letters are 0 to 100 high.
RING = "M98 50A46 45 0 1 1 6 50A46 45 0 1 1 98 50Z"
ARCH = "M6 44C6 19 23 5 46 5C68 5 83 19 83 44V98"
LETTERS = {
    "a": (RING + "M98 3V98", 125), "b": (RING + "M6 -34V98", 118), "c": ("M87 21A46 45 0 1 0 87 79", 101), "d": (RING + "M98 -34V98", 125),
    "e": ("M6 50H98A46 45 0 1 0 85.5 81.5", 118), "f": ("M54 -34H48C30 -34 21 -25 21 -6V98M0 6H48", 62),
    "g": (RING + "M98 3V92C98 119 78 134 50 134C30 134 15 125 9 111", 125), "h": ("M6 -34V98" + ARCH, 109), "i": ("M6 3V98M6 -31V-18", 34),
    "k": ("M6 -34V98M74 3L6 61M30 41L78 98", 92), "l": ("M6 -34V98", 34),
    "m": ("M6 3V98M6 42C6 19 20 5 39 5C59 5 71 19 71 42V98M71 42C71 19 85 5 104 5C124 5 136 19 136 42V98", 162), "n": ("M6 3V98" + ARCH, 109),
    "o": (RING, 118), "p": (RING + "M6 3V134", 118), "r": ("M6 3V98M6 42C6 17 24 6 50 6H58", 70),
    "s": ("M81 24C77 12 63 5 45 5C24 5 9 14 9 27C9 41 24 45 45 48C66 51 84 57 84 73C84 87 68 95 45 95C24 95 11 88 7 74", 104),
    "t": ("M21 -24V74C21 90 29 98 44 98H52M0 6H50", 66), "u": ("M83 3V98M6 3V57C6 82 22 96 45 96C68 96 83 82 83 57", 109),
    "v": ("M4 3L44 98L84 3", 98), "w": ("M4 3L36 98L68 3L100 98L132 3", 146), "y": ("M4 3L45 98M86 3L43 102C35 122 26 134 7 134", 100),
    "?": ("M6 -8C8 -24 20 -34 38 -34C58 -34 70 -22 70 -6C70 18 38 22 38 50V60M38 85V98", 86), " ": ("", 62),
}


def letters(words, rng=None):
    """Words in the letters of the logo, and how wide they are. With `rng`, badly typed: every letter has its own size, height and tilt."""
    body, x = "", 0
    for ch in words:
        path, width = LETTERS[ch]
        size = rng.uniform(.72, 1.18) if rng else 1
        if path:
            move = f"translate({x:.0f} {rng.randint(-26, 26) + 50 * (1 - size):.0f})rotate({rng.randint(-17, 17)} 50 50)scale({size:.2f})" if rng else f"translate({x})"
            body += f'<path transform="{move}" d="{path}"/>'
        x += width * size
    return body, x


def cover(pairs, theme, c):
    """The card at the top of the README: messy Banglish goes into the logo, and clean English comes out."""
    rng, each, scale = random.Random(4), 4, .125
    total, share = each * len(pairs), 100 / len(pairs)
    at = lambda part: f"{share * part:.2f}%"  # a moment inside one line's turn
    logo = (ASSETS / f"logo-{theme}.svg").read_text(encoding="utf-8")
    box = re.search(r'viewBox="([^"]+)"', logo)[1]
    logo = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", logo.strip())
    style = (f".in,.out{{animation:in {total}s infinite both}}.out{{animation-name:out}}"
             f"@keyframes in{{0%{{opacity:0;transform:none}}{at(.1)}{{opacity:1}}{at(.28)}{{opacity:1;transform:none;animation-timing-function:cubic-bezier(.6,0,.8,.4)}}"
             f"{at(.52)}{{opacity:1;transform:translateX(330px)}}{at(.53)},to{{opacity:0;transform:translateX(330px)}}}}"
             f"@keyframes out{{0%,{at(.46)}{{opacity:0;transform:translateX(-300px)}}{at(.47)}{{opacity:1;transform:translateX(-300px);"
             f"animation-timing-function:cubic-bezier(.1,.7,.3,1)}}{at(.72)}{{opacity:1;transform:none}}{at(.92)}{{opacity:1;transform:none}}{at(.99)},to{{opacity:0;transform:none}}}}"
             "@media(prefers-reduced-motion:reduce){.in,.out{animation:none}.in:not(.first),.out:not(.first){display:none}}")
    left = right = ""
    for i, (typed, meant) in enumerate(pairs):
        when = f'class="{{}}{" first" if not i else ""}" style="animation-delay:{i * each}s"'
        shape, width = letters(typed, rng)
        left += f'<g {when.format("in")}><g transform="translate({318 - width * scale:.0f} 153)scale({scale})">{shape}</g></g>'
        right += f'<g {when.format("out")}><g transform="translate(690 153)scale({scale})">{letters(meant)[0]}</g></g>'
    pen = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    body = (f'<style>{style}</style><rect x=".5" y=".5" width="999" height="319" rx="28" fill="{c["card"]}" stroke="{c["edge"]}"/>'
            '<clipPath id="l"><path d="M0 0H374V320H0z"/></clipPath><linearGradient id="f"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient>'
            '<mask id="r" maskUnits="userSpaceOnUse" x="0" y="0" width="1000" height="320"><rect x="664" width="24" height="320" fill="url(#f)"/><path fill="#fff" d="M687 0H1000V320H687z"/></mask>'
            f'<g clip-path="url(#l)" {pen} stroke="{c["muted"]}" stroke-width="13">{left}</g><g mask="url(#r)" {pen} stroke="{c["text"]}" stroke-width="15">{right}</g>'
            f'<svg x="330" y="119.6" width="340" height="80.8" viewBox="{box}">{logo}</svg>')
    return svg(1000, 320, "Shagred: messy Banglish goes into the logo and clean English comes out", body)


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
    # The messy lines are made by Shagred: the shortest of six, so the messiest
    pairs = [(min(variants(neat, "short", 6, "1"), key=len), meant) for neat, meant in (
        ("amar order kothay?", "where is my order?"), ("taka ferot chai", "i want a refund"),
        ("order cancel kore den", "please cancel my order"), ("menu dekhte chai", "show me the menu"))]
    for theme, colors in THEMES.items():
        (ASSETS / f"cover-{theme}.svg").write_text(cover(pairs, theme, colors), encoding="utf-8")
        (ASSETS / f"scores-{theme}.svg").write_text(chart(results, colors), encoding="utf-8")
