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
WIDE, LEFT, RIGHT, TOP, ROW, BAR = 760, 196, 566, 76, 42, 16


def bar(x: float, end: float, y: float, color: str) -> str:
    """Square on the left, round on the right."""
    r = min(4, (end - x) / 2)
    return f'<path fill="{color}" d="M{x:.1f} {y}H{end - r:.1f}a{r:.1f} {r:.1f} 0 0 1 {r:.1f} {r:.1f}V{y + BAR - r:.1f}a{r:.1f} {r:.1f} 0 0 1 -{r:.1f} {r:.1f}H{x:.1f}z"/>'


def draw(rows: list[tuple[str, float, float]], look: str) -> str:
    text, quiet, empty, banglish_color, lost_color = LOOKS[look]
    high = TOP + ROW * len(rows)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high}" width="{WIDE}" height="{high}" role="img" '
           'aria-label="Scores of AIs in Banglish and in English" '
           "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\" font-size=\"18\">",
           f'<rect x="0" y="17" width="14" height="14" rx="3" fill="{banglish_color}"/><text x="22" y="30" fill="{text}">Right in Banglish</text>',
           f'<rect x="196" y="17" width="14" height="14" rx="3" fill="{lost_color}"/><text x="218" y="30" fill="{text}">Lost, compared with English</text>',
           f'<text x="656" y="30" text-anchor="end" font-weight="600" fill="{text}">Banglish</text>',
           f'<text x="{WIDE - 2}" y="30" text-anchor="end" fill="{quiet}">English</text>']
    size = (RIGHT - LEFT) / 100
    for n, (name, english, banglish) in enumerate(rows):
        y = TOP - 14 + ROW * n
        line = y + BAR / 2 + 6.5
        end = LEFT + banglish * size
        out += [f'<text x="0" y="{line}" fill="{text}">{escape(name)}</text>', bar(LEFT, RIGHT, y, empty), bar(LEFT, end, y, banglish_color)]
        if (english - banglish) * size > 4:  # with a small gap between the two
            out[-1] = f'<rect x="{LEFT}" y="{y}" width="{end - LEFT:.1f}" height="{BAR}" fill="{banglish_color}"/>'
            out.append(bar(end + 2, LEFT + english * size, y, lost_color))
        out += [f'<text x="656" y="{line}" text-anchor="end" font-weight="600" fill="{text}">{banglish:.1f}%</text>',
                f'<text x="{WIDE - 2}" y="{line}" text-anchor="end" fill="{quiet}">{english:.1f}%</text>']
    return "\n".join(out) + "\n</svg>\n"


table = re.findall(r"^\| (.+?) \| ([\d.]+)% \| \*\*([\d.]+)%\*\* \|", (ROOT / "docs/scores.md").read_text(encoding="utf-8"), re.M)
rows = [(name, float(english), float(banglish)) for name, english, banglish in table]
for look in LOOKS:
    (ROOT / f"assets/scores-{look}.svg").write_text(draw(rows, look), encoding="utf-8")
print(f"Drew {len(rows)} AIs")
