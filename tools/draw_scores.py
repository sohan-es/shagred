#!/usr/bin/env python3
"""Draws the score chart of the README from the table in docs/scores.md.   python3 tools/draw_scores.py"""
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOOKS = {  # text, quiet text, empty bar, Banglish, lost
    "light": ("#111315", "#59636E", "#EDF1F0", "#0A8F7A", "#E8703A"),
    "dark": ("#F0F6FC", "#9198A1", "#1B2229", "#00A886", "#E8703A"),
}
WIDE, LEFT, RIGHT, TOP, ROW, BAR = 760, 222, 566, 78, 44, 8


def icon(name: str, y: float, look: str) -> str:
    """The logo of the family, such as claude or gpt, 22 wide."""
    svg = (ROOT / f"tools/icons/{re.match('[a-z]+', name.lower())[0]}.svg").read_text(encoding="utf-8")
    color = LOOKS[look][0]
    if look == "dark":
        svg = svg.replace("#082dff", color)  # this blue can't be seen on a dark page
    inside = re.sub("<title>.*?</title>", "", svg[svg.index(">") + 1:svg.rindex("</svg>")])
    return f'<g transform="translate(0 {y}) scale({22 / 24:.4f})" fill="{color}" fill-rule="evenodd">{inside}</g>'


def label(name: str, quiet: str) -> str:
    """The size of the AI, such as 95B, is written quietly."""
    return re.sub(r" (\d+B)$", rf'<tspan fill="{quiet}"> \1</tspan>', escape(name))


def bar(x: float, end: float, y: float, color: str) -> str:
    return f'<rect x="{x:.1f}" y="{y}" width="{end - x:.1f}" height="{BAR}" rx="{BAR / 2:g}" fill="{color}"/>'


def draw(rows: list[tuple[str, float, float]], look: str) -> str:
    text, quiet, empty, banglish_color, lost_color = LOOKS[look]
    high = TOP + ROW * len(rows)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high}" width="{WIDE}" height="{high}" role="img" '
           'aria-label="Scores of AIs in Banglish and in English" '
           "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\" font-size=\"18\">",
           f'<circle cx="{LEFT + 5}" cy="24" r="5" fill="{banglish_color}"/><text x="{LEFT + 18}" y="30" fill="{quiet}">Banglish</text>',
           f'<circle cx="{LEFT + 119}" cy="24" r="5" fill="{lost_color}"/><text x="{LEFT + 132}" y="30" fill="{quiet}">Lost from English</text>',
           f'<text x="656" y="30" text-anchor="end" font-weight="600" fill="{text}">Banglish</text>',
           f'<text x="{WIDE - 2}" y="30" text-anchor="end" fill="{quiet}">English</text>']
    size = (RIGHT - LEFT) / 100
    for n, (name, english, banglish) in enumerate(rows):
        y = TOP - 14 + ROW * n
        line = y + BAR / 2 + 6.5
        end = LEFT + banglish * size
        out += [icon(name, y + BAR / 2 - 11, look), f'<text x="34" y="{line}" fill="{text}">{label(name, quiet)}</text>',
                bar(LEFT, RIGHT, y, empty), bar(LEFT, end, y, banglish_color)]
        if (english - banglish) * size > BAR:  # else it is too small to see
            out.append(bar(end + 2, LEFT + english * size, y, lost_color))
        out += [f'<text x="656" y="{line}" text-anchor="end" font-weight="600" fill="{text}">{banglish:.1f}%</text>',
                f'<text x="{WIDE - 2}" y="{line}" text-anchor="end" fill="{quiet}">{english:.1f}%</text>']
    return "\n".join(out) + "\n</svg>\n"


table = re.findall(r"^\| (.+?) \| ([\d.]+)% \| \*\*([\d.]+)%\*\* \|", (ROOT / "docs/scores.md").read_text(encoding="utf-8"), re.M)
rows = [(name, float(english), float(banglish)) for name, english, banglish in table]
for look in LOOKS:
    (ROOT / f"assets/scores-{look}.svg").write_text(draw(rows, look), encoding="utf-8")
print(f"Drew {len(rows)} AIs")
