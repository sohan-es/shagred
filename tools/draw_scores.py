#!/usr/bin/env python3
"""Draws the score chart of the README from the table in docs/scores.md.   python3 tools/draw_scores.py"""
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOOKS = {  # text, quiet text, empty bar, grid
    "light": ("#111315", "#59636E", "#EEF0F0", "#D1D9E0"),
    "dark": ("#F0F6FC", "#9198A1", "#1B2229", "#30363D"),
}
COLORS = {  # one for each family: on a light page, on a dark page
    "claude": ("#D97757", "#D97757"), "gpt": ("#10A37F", "#10A37F"), "mistral": ("#FFAF00", "#FFAF00"),
    "gemma": ("#4285F4", "#4285F4"), "qwen": ("#7A5CFF", "#8B70FF"), "llama": ("#0064E0", "#0A6CF0"),
}
WIDE, LEFT, RIGHT, TOP, ROW, BAR = 760, 254, 524, 44, 44, 7
COLUMNS = (236, 542, 654)  # where the lines between the columns are


def family(name: str) -> str:
    return re.match("[a-z]+", name.lower())[0]


def icon(name: str, y: float, look: str) -> str:
    """The logo of the family, such as claude or gpt, 22 wide."""
    svg = (ROOT / f"tools/icons/{family(name)}.svg").read_text(encoding="utf-8")
    color = LOOKS[look][0]
    if look == "dark":
        svg = svg.replace("#082dff", color)  # this blue can't be seen on a dark page
    inside = re.sub("<title>.*?</title>", "", svg[svg.index(">") + 1:svg.rindex("</svg>")])
    return f'<g transform="translate(16 {y}) scale({22 / 24:.4f})" fill="{color}" fill-rule="evenodd">{inside}</g>'


def label(name: str, quiet: str) -> str:
    """The size of the AI, such as 95B, is written quietly."""
    return re.sub(r" (\d+B)$", rf'<tspan fill="{quiet}"> \1</tspan>', escape(name))


def bar(x: float, end: float, y: float, color: str) -> str:
    return f'<rect x="{x:.1f}" y="{y}" width="{end - x:.1f}" height="{BAR}" fill="{color}"/>'


def draw(rows: list[tuple[str, float, float]], look: str) -> str:
    text, quiet, empty, grid = LOOKS[look]
    end = TOP + ROW * len(rows)
    high = end + 12
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high}" width="{WIDE}" height="{high}" role="img" '
           'aria-label="Scores of AIs in Banglish and in English" '
           "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\" font-size=\"18\">",
           f'<path d="M.5 .5H{WIDE - .5}V{end - .5}H.5Z{"".join(f"M{x}.5 0V{end}" for x in COLUMNS)}'
           f'{"".join(f"M0 {TOP + ROW * n - .5}H{WIDE}" for n in range(len(rows)))}" fill="none" stroke="{grid}"/>',
           f'<text x="16" y="28.5" fill="{quiet}">AI</text>',
           f'<text x="638" y="28.5" text-anchor="end" font-weight="600" fill="{text}">Banglish</text>',
           f'<text x="744" y="28.5" text-anchor="end" fill="{quiet}">English</text>']
    size = (RIGHT - LEFT) / 100
    for n, (name, english, banglish) in enumerate(rows):
        y = TOP + (ROW - BAR) / 2 + ROW * n
        line = y + BAR / 2 + 6.5
        color = COLORS[family(name)][look == "dark"]
        out += [icon(name, y + BAR / 2 - 11, look), f'<text x="50" y="{line}" fill="{text}">{label(name, quiet)}</text>',
                bar(LEFT, RIGHT, y, empty), bar(LEFT, LEFT + banglish * size, y, color),
                f'<text x="638" y="{line}" text-anchor="end" font-weight="600" fill="{text}">{banglish:.1f}%</text>',
                f'<text x="744" y="{line}" text-anchor="end" fill="{quiet}">{english:.1f}%</text>']
    return "\n".join(out) + "\n</svg>\n"


table = re.findall(r"^\| (.+?) \| ([\d.]+)% \| \*\*([\d.]+)%\*\* \|", (ROOT / "docs/scores.md").read_text(encoding="utf-8"), re.M)
rows = [(name, float(english), float(banglish)) for name, english, banglish in table]
for look in LOOKS:
    (ROOT / f"assets/scores-{look}.svg").write_text(draw(rows, look), encoding="utf-8")
print(f"Drew {len(rows)} AIs")
