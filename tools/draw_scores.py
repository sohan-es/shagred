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
TITLE = "Which AI understands Banglish?"
WIDE_TEXT = (["A benchmark for LLMs, and a tool to test your own AI.", "Banglish is Bangla typed in English letters, like \u201camr oder kothai vai\u201d."],
             ["500 questions, 5 ways of typing Banglish. AI wrote them, and a person checked 30."])
PHONE_TEXT = (["A benchmark for LLMs, and a tool to test", "your own AI. Banglish is Bangla typed in", "English letters: \u201camr oder kothai vai\u201d."],
              ["500 questions, 5 ways of typing Banglish.", "AI wrote them, and a person checked 30."])
BAR, PAD = 7, 24


def family(name: str) -> str:
    return re.match("[a-z]+", name.lower())[0]


def icon(name: str, y: float, look: str) -> str:
    """The logo of the family, such as claude or gpt, 22 wide."""
    svg = (ROOT / f"tools/icons/{family(name)}.svg").read_text(encoding="utf-8")
    color = LOOKS[look][0]
    if look == "dark":
        svg = svg.replace("#082dff", color)  # this blue can't be seen on a dark page
    inside = re.sub("<title>.*?</title>", "", svg[svg.index(">") + 1:svg.rindex("</svg>")])
    return f'<g transform="translate({PAD} {y}) scale({22 / 24:.4f})" fill="{color}" fill-rule="evenodd">{inside}</g>'


def label(name: str, quiet: str) -> str:
    """The size of the AI, such as 95B, is written quietly."""
    return re.sub(r" (\d+B)$", rf'<tspan fill="{quiet}"> \1</tspan>', escape(name))


def bar(x: float, end: float, y: float, color: str) -> str:
    return f'<rect x="{x:.1f}" y="{y}" width="{end - x:.1f}" height="{BAR}" fill="{color}"/>'


def write(x: float, y: float, words: str, color: str, more: str = "") -> str:
    return f'<text x="{x}" y="{y}" fill="{color}"{more}>{words}</text>'


def draw(rows: list[tuple[str, float, float]], look: str, phone: bool) -> str:
    """One card: the title, the table and a note. On a phone the bar goes under the name."""
    text, quiet, empty, grid = LOOKS[look]
    wide, row = (420, 64) if phone else (838, 48)
    about, note = PHONE_TEXT if phone else WIDE_TEXT
    english_x, banglish_x = wide - PAD, wide - PAD - (84 if phone else 120)
    left, right = (PAD, wide - PAD) if phone else (286, 572)
    top = 80 + 27 * len(about) + 10  # where the table starts
    first = top + 44
    end = first + row * len(rows)
    high = end + 27 * len(note) + 25
    end_text, bold = ' text-anchor="end"', ' text-anchor="end" font-weight="600"'
    lines = [f"M0 {y - .5}H{wide}" for y in [top, *(first + row * n for n in range(len(rows) + 1))]]
    if not phone:
        lines += [f"M{x}.5 {top}V{end}" for x in (262, 596, 716)]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high}" width="{wide}" height="{high}" role="img" '
           f'aria-label="{TITLE} Scores of {len(rows)} AIs in Banglish and in English" '
           "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\" font-size=\"18\">",
           f'<path d="M.5 .5H{wide - .5}V{high - .5}H.5Z{"".join(lines)}" fill="none" stroke="{grid}"/>',
           write(PAD, 52, TITLE, text, f' font-size="{21 if phone else 30}" font-weight="600"'),
           *(write(PAD, 88 + 27 * n, words, quiet) for n, words in enumerate(about)),
           write(PAD, top + 28.5, "AI", quiet), write(banglish_x, top + 28.5, "Banglish", text, bold),
           write(english_x, top + 28.5, "English", quiet, end_text),
           *(write(PAD, end + 32 + 27 * n, words, quiet) for n, words in enumerate(note))]
    for n, (name, english, banglish) in enumerate(rows):
        middle = first + row * n + (24 if phone else row / 2)
        y = middle + 20 if phone else middle - BAR / 2
        out += [icon(name, middle - 11, look), write(PAD + 34, middle + 6.5, label(name, quiet), text),
                bar(left, right, y, empty), bar(left, left + banglish * (right - left) / 100, y, COLORS[family(name)][look == "dark"]),
                write(banglish_x, middle + 6.5, f"{banglish:.1f}%", text, bold), write(english_x, middle + 6.5, f"{english:.1f}%", quiet, end_text)]
    return "\n".join(out) + "\n</svg>\n"


table = re.findall(r"^\| (.+?) \| ([\d.]+)% \| \*\*([\d.]+)%\*\* \|", (ROOT / "docs/scores.md").read_text(encoding="utf-8"), re.M)
rows = [(name, float(english), float(banglish)) for name, english, banglish in table]
for look in LOOKS:
    for phone in (False, True):
        (ROOT / f"assets/scores-{'phone-' * phone}{look}.svg").write_text(draw(rows, look, phone), encoding="utf-8")
print(f"Drew {len(rows)} AIs")
