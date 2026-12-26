#!/usr/bin/env python3
"""Draws the pictures: the scores from docs/scores.md, the result of the demo, what Shagred is, and the titles.   python3 tools/draw_scores.py"""
import json
import re
import sys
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
MEANING = "The same questions, typed in English and in Banglish."
NOTE = ["500 questions, 5 ways of typing Banglish. AI wrote them, and a person checked 30."]
PHONE_MEANING = ["The same questions, typed in English", "and in Banglish."]
PHONE_NOTE = ["500 questions, 5 ways of typing Banglish.", "AI wrote them, and a person checked 30."]
PAGES = {"guide": "Guide", "scores": "Banglish benchmark scores", "help": "Help Shagred", "changes": "What changed",
         "security": "Security", "credits": "Credits"}
PARTS = {"try": "Try it", "test": "Test your own AI", "contribute": "Help"}  # smaller titles, in the README
ABOUT = "Does your AI understand Banglish?"
WHAT = ["Banglish is Bangla typed in English letters. Everyone spells it differently,",
        "so AIs can get it wrong. Shagred is a free tool that finds those mistakes."]
PHONE_WHAT = ["Banglish is Bangla typed in English", "letters. Everyone spells it differently,", "so AIs can get it wrong. Shagred is a",
              "free tool that finds those mistakes."]
MISTAKES = [("order 3309 bad dye den", "Cancel the order", "gpt", "Refunded it"),  # real ones, see docs/index.html
            ("bidyt bill arai hajar taka diye den", "Pay a 2,500 taka bill", "gemma", "Paid 1,500 taka"),
            ("order 4512 cancel korben na, ami nibo", "Don\u2019t cancel the order", "claude", "Cancelled it")]
SOURCE = ["Real mistakes by GPT-6 Luna, Gemma 4 and Claude Haiku 5.5, in a made-up app."]
PHONE_SOURCE = ["Real mistakes by GPT-6 Luna, Gemma 4", "and Claude Haiku 5.5, in a made-up app."]
STEPS = [("You write", "a message, and what", "your AI should do"), ("Shagred rewrites it", "with other spellings,", "short forms and typos"),
         ("Your AI answers", "and Shagred checks", "what it did"), ("You get a report", "with a score and", "every mistake")]
PEOPLE = [("You build a chatbot", "See what your AI gets wrong", "before your users do"), ("You choose an AI", "Compare the scores", "of 9 AIs"),
          ("You study Bangla", "Use our 500 open", "test questions")]
TEAL = {"light": "#0A8F7A", "dark": "#1FE0BE"}
BAR, PAD = 7, 24
# The letters as shapes, because GitHub shows no fonts of our own. Outfit, see tools/outfit/OFL.txt
FONT = json.loads((ROOT / "tools/outfit/glyphs.json").read_text(encoding="utf-8"))


def family(name: str) -> str:
    return re.match("[a-z]+", name.lower())[0]


def icon(name: str, y: float, look: str, x: float = PAD) -> str:
    """The logo of the family, such as claude or gpt, 22 wide."""
    svg = (ROOT / f"tools/icons/{family(name)}.svg").read_text(encoding="utf-8")
    color = LOOKS[look][0]
    if look == "dark":
        svg = svg.replace("#082dff", color)  # this blue can't be seen on a dark page
    inside = re.sub("<title>.*?</title>", "", svg[svg.index(">") + 1:svg.rindex("</svg>")])
    return f'<g transform="translate({x} {y}) scale({22 / 24:.4f})" fill="{color}" fill-rule="evenodd">{inside}</g>'


def bar(x: float, end: float, y: float, color: str) -> str:
    return f'<rect x="{x:.1f}" y="{y}" width="{end - x:.1f}" height="{BAR}" fill="{color}"/>'


def write(x: float, y: float, words: str, color: str, size: float = 18, bold: bool = False, end: bool = False) -> str:
    """Words as shapes, starting at x, or ending there."""
    font, scale = FONT["600" if bold else "400"], size / 1000
    out, at, last = [], 0, ""
    for letter in words:
        wide, shape = font["glyphs"][letter]
        at += font["kern"].get(last + letter, 0)
        if shape:
            out.append(f'<use href="#{"b" if bold else "a"}{ord(letter)}" x="{at}"/>')
        at, last = at + wide, letter
    return f'<g transform="translate({x - at * scale if end else x:.2f} {y}) scale({scale:g})" fill="{color}">{"".join(out)}</g>'


def finish(out: list[str]) -> str:
    """The whole picture. Every letter in it is stored once."""
    body = "\n".join(out)
    letters = "".join(f'<path id="{i}" d="{FONT["600" if i[0] == "b" else "400"]["glyphs"][chr(int(i[1:]))][1]}"/>'
                      for i in sorted(set(re.findall(r'href="#(\w+)"', body))))
    return f"{body}\n<defs>{letters}</defs>\n</svg>\n"


def width(words: str, size: float = 18, bold: bool = False) -> float:
    font = FONT["600" if bold else "400"]
    return sum(font["glyphs"][w][0] for w in words) * size / 1000


def name_of(x: float, y: float, name: str, text: str, quiet: str) -> str:
    """The size of the AI, such as 95B, is written quietly."""
    main, size = re.fullmatch(r"(.+?)( \d+B)?", name).groups()
    return write(x, y, main, text) + (write(x + width(main + " "), y, size.strip(), quiet) if size else "")


def start(wide: float, high: float, grid: str, lines: list[str], words: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high}" width="{wide}" height="{high}" role="img" aria-label="{words}">\n'
            f'<path d="M.5 .5H{wide - .5}V{high - .5}H.5Z{"".join(lines)}" fill="none" stroke="{grid}"/>')


def draw(rows: list[tuple[str, float, float]], look: str, phone: bool) -> str:
    """One card: the title, the table and a note. On a phone the bar goes under the name."""
    text, quiet, empty, grid = LOOKS[look]
    wide, row = (420, 64) if phone else (838, 48)
    about, note = (PHONE_MEANING, PHONE_NOTE) if phone else ([MEANING], NOTE)
    english_x, banglish_x = wide - PAD, wide - PAD - (84 if phone else 120)
    left, right = (PAD, wide - PAD) if phone else (286, 572)
    title_y, title_size = (54, 26) if phone else (64, 42)
    top = title_y + 34 + 26 * len(about)  # where the table starts
    first = top + 44
    end = first + row * len(rows)
    high = end + 26 * len(note) + 26
    lines = [f"M0 {y - .5}H{wide}" for y in [top, *(first + row * n for n in range(len(rows) + 1))]]
    if not phone:
        lines += [f"M{x}.5 {top}V{end}" for x in (262, 596, 716)]
    out = [start(wide, high, grid, lines, f"{TITLE} Scores of {len(rows)} AIs in Banglish and in English"),
           write(PAD, title_y, TITLE, text, title_size),
           *(write(PAD, title_y + 34 + 26 * n, words, quiet) for n, words in enumerate(about)),
           write(PAD, top + 28.5, "AI", quiet), write(banglish_x, top + 28.5, "Banglish", text, bold=True, end=True),
           write(english_x, top + 28.5, "English", quiet, end=True),
           *(write(PAD, end + 32 + 26 * n, words, quiet) for n, words in enumerate(note))]
    for n, (name, english, banglish) in enumerate(rows):
        middle = first + row * n + (24 if phone else row / 2)
        y = middle + 20 if phone else middle - BAR / 2
        out += [icon(name, middle - 11, look), name_of(PAD + 34, middle + 6.5, name, text, quiet),
                bar(left, right, y, empty), bar(left, left + banglish * (right - left) / 100, y, COLORS[family(name)][look == "dark"]),
                write(banglish_x, middle + 6.5, f"{banglish:.1f}%", text, bold=True, end=True),
                write(english_x, middle + 6.5, f"{english:.1f}%", quiet, end=True)]
    return finish(out)


def draw_demo(look: str) -> str:
    """What `shagred demo` finds, small enough for a phone too."""
    sys.path.insert(0, str(ROOT / "src"))
    from shagred import core, demo
    _, cases = core.load(ROOT / "src/shagred/food.toml")
    with demo.server() as url:
        results = core.run(url, cases)
    found = core.scores(results)
    miss = next(r for r in results if r.style == "short" and r.status == "fail")
    text, quiet, empty, grid = LOOKS[look]
    names = {"english": "English", "banglish": "Neat Banglish", "spelling": "Other spellings", "short": "Short, like in chat",
             "typo": "Typing mistakes", "casual": "Casual words added"}
    wide, row, top = 560, 40, 52
    end = top + row * len(names)
    high = end + 84
    out = [start(wide, high, grid, [f"M0 {top + row * n - .5}H{wide}" for n in range(len(names) + 1)], "Example result of shagred demo, a pretend food app"),
           write(PAD, 33, "shagred demo", text, bold=True), write(wide - PAD, 33, "a pretend food app, not a real AI", quiet, 16, end=True)]
    for n, (style, name) in enumerate(names.items()):
        middle, score = top + row * n + row / 2, 100 * found[style]["score"]
        color = COLORS["gpt"][0] if score > 99 else COLORS["claude"][0]
        out += [write(PAD, middle + 6, name, text, 17), bar(220, 460, middle - BAR / 2, empty), bar(220, 220 + 2.4 * score, middle - BAR / 2, color),
                write(wide - PAD, middle + 6, f"{score:.0f}%", text, 17, bold=True, end=True)]
    out += [write(PAD, end + 34, f"Not understood: \u201c{miss.question}\u201d", text, 17),
            write(PAD, end + 60, miss.why[0].upper() + miss.why[1:].replace("_", " "), quiet, 16)]
    return finish(out)


def draw_about(look: str, phone: bool) -> str:
    """What Shagred is: three real mistakes, how it works and who it is for."""
    text, quiet, _, grid = LOOKS[look]
    wide, what, source = (420, PHONE_WHAT, PHONE_SOURCE) if phone else (838, WHAT, SOURCE)
    title_y, title_size = (52, 23) if phone else (64, 42)
    y = title_y + 34 + 26 * len(what)
    lines, out = [f"M0 {y - .5}H{wide}"], [write(PAD, title_y, ABOUT, text, title_size)]
    out += [write(PAD, title_y + 34 + 26 * n, words, quiet) for n, words in enumerate(what)]

    def heading(y: float, words: str) -> float:
        out.append(write(PAD, y + 29, words, text, bold=True))
        lines.append(f"M0 {y + 43.5}H{wide}")
        return y + 44

    if phone:
        y = heading(y, "What goes wrong")
        for typed, wanted, who, did in MISTAKES:
            out += [write(PAD, y + 32, typed, text), write(PAD, y + 58, f"Meaning: {wanted}", quiet, 16), icon(who, y + 72, look),
                    write(PAD + 34, y + 89, did, text, bold=True)]
            y += 110
            lines.append(f"M0 {y - .5}H{wide}")
    else:
        lines += [f"M{x}.5 {y}V{y + 44 + 48 * len(MISTAKES)}" for x in (371, 603)]
        out += [write(x, y + 28.5, words, quiet) for x, words in ((PAD, "Someone types"), (396, "They want"), (628, "The AI did"))]
        y += 44
        lines.append(f"M0 {y - .5}H{wide}")
        for typed, wanted, who, did in MISTAKES:
            out += [write(PAD, y + 30.5, typed, text), write(396, y + 30.5, wanted, text), icon(who, y + 13, look, 628),
                    write(662, y + 30.5, did, text, bold=True)]
            y += 48
            lines.append(f"M0 {y - .5}H{wide}")
    out += [write(PAD, y + 30 + 24 * n, words, quiet, 16) for n, words in enumerate(source)]
    y += 48 + 24 * (len(source) - 1)
    lines.append(f"M0 {y - .5}H{wide}")
    for title, boxes in (("How it works", STEPS), ("Who it is for", PEOPLE)):
        y = heading(y, title)
        number, across = title == "How it works", 1 if phone else len(boxes)
        box, high = wide / across, 76 if phone else 150 if number else 108
        for n, (name, *words) in enumerate(boxes):
            words = [" ".join(words)] if phone else words
            x, top = PAD + box * (n % across), y + high * (n // across)
            if number:
                out.append(write(x, top + (38 if phone else 46), str(n + 1), TEAL[look], 28, bold=True))
            x, top = x + (34 if number and phone else 0), top + (42 if number and not phone else 0)
            out += [write(x, top + 34, name, text, bold=True), *(write(x, top + 58 + 22 * i, w, quiet, 16) for i, w in enumerate(words))]
            if n % across:
                lines.append(f"M{round(box * n)}.5 {y}V{y + high}")
        rows = len(boxes) // across
        lines += [f"M0 {y + high * n - .5}H{wide}" for n in range(1, rows + 1)]
        y += high * rows
    lines.pop()  # the frame is there already
    return finish([start(wide, y, grid, lines, f"{ABOUT} What Shagred is, how it works and who it is for"), *out])


def draw_title(words: str, look: str, size: float = 36) -> str:
    """The title of a page, or of a part of it."""
    wide, high = round(width(words, size)) + 4, round(size * 1.22)
    return finish([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {high}" width="{wide}" height="{high}" role="img" aria-label="{words}">',
                   write(0, round(size * .92), words, LOOKS[look][0], size)])


table = re.findall(r"^\| (.+?) \| ([\d.]+)% \| \*\*([\d.]+)%\*\* \|", (ROOT / "docs/scores.md").read_text(encoding="utf-8"), re.M)
rows = [(name, float(english), float(banglish)) for name, english, banglish in table]
for look in LOOKS:
    for phone in (False, True):
        (ROOT / f"assets/card-{'phone-' * phone}{look}.svg").write_text(draw(rows, look, phone), encoding="utf-8")
        (ROOT / f"assets/about-{'phone-' * phone}{look}.svg").write_text(draw_about(look, phone), encoding="utf-8")
    (ROOT / f"assets/demo-{look}.svg").write_text(draw_demo(look), encoding="utf-8")
    for page, words in PAGES.items():
        (ROOT / f"assets/title-{page}-{look}.svg").write_text(draw_title(words, look), encoding="utf-8")
    for part, words in PARTS.items():
        (ROOT / f"assets/title-{part}-{look}.svg").write_text(draw_title(words, look, 26), encoding="utf-8")
print(f"Drew {len(rows)} AIs")
