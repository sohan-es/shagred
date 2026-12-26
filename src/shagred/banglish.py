"""Turns one neat Banglish line into the ways people really type it.

No AI and no network: spellings counted in real posts, a few sound rules, and typing slips.
The same seed always gives the same questions, so two test runs can be compared.
"""

from __future__ import annotations

import json
import random
import re
from importlib.resources import files

# {spelling: times used} for each word, counted in real posts by tools/build_spellings.py
COUNTED = json.loads((files("shagred") / "spellings.json").read_text(encoding="utf-8"))

# Words that are too rare in those posts. These spellings are OUR GUESS, not counted: please correct them.
# The first is the neat spelling, and is used most. A word may appear in one line only (tests check this).
GUESSED = """
booking buking boking
appointment apointment appoinment
sare sharhe sarhe saare
arai aray arhai
dersho derso deresho
pach panch pac
sho shoto
"""
GUESSED_MAIN = 0.75  # share of the neat spelling: about what common words have in the real posts

# Sounds that people write in more than one way, for words that are not in the lists.
# The number is how often people did it in the same real posts.
SOUNDS = (("bh", "v", .23), ("sh", "s", .20), ("ch", "c", .20), ("^e", "a", .19), ("dh", "d", .13), ("kh", "k", .09),
          ("aa", "a", .06), ("y$", "i", .05), ("th", "t", .05), ("u", "o", .035), ("e$", "a", .025), ("v", "bh", .02))

# In real posts of 4 to 9 words that have a shortened word: how many words are short
SHORT_WORDS = {1: .85, 2: .13, 3: .02}
SHORT_RARE = .04  # how often a word is shortened in those posts, for words without a known short form

# Changing these could turn "do it" into "don't do it", so they always stay as written.
NEGATIVES = frozenset("na naa nah nh nai nay nei ni ne no noi noy ny not never dont don't".split())

# Endings that are stuck onto a word: "ordertar" is "order" + "tar"
ENDINGS = ("gulo", "tar", "ta", "er", "te")

# Words people put before and after a question, with how many of the real posts start or end that way
STARTS = {"vai": 13754, "bro": 4085, "bhai": 2716, "vaiya": 1875, "apu": 712}
ENDS = {"plz": 3290, "vai": 2627, "bro": 1701, "please": 878}

# More real words that a slip must not make by accident: "taka" (money) -> "tala" (lock). Some are rude.
OTHER_WORDS = frozenset("""
aar amra tomra tara ora kora kori kari tala taja asa asha thaka deri dari bari gari kaka mama
kal kalo khala khali chal chad mone mane dam din dine rate raat sob shob bal baal sala shala koran
jua haar kale kule kota kali kobo kuchu chulo chia boken bokte bokbo rakho vana sate patan patate pai bao bhao
delhi lunch pain sea seat noun loin car shit pee
""".split())

# The key next to it, on a phone. Only swaps that still look like the word: a vowel for a vowel, a consonant for a consonant.
KEYS = {
    "b": "vn", "c": "xv", "d": "sf", "f": "dg", "g": "fh", "h": "gj", "i": "uo", "j": "hk", "k": "jl", "l": "k",
    "m": "n", "n": "bm", "o": "i", "p": "", "r": "t", "s": "d", "t": "r", "u": "i", "v": "cb",
}

GROUPS = [line.split() for line in GUESSED.split("\n") if line.strip()]
# {spelling: every spelling of that word, with its weight}
WAYS: dict[str, dict[str, float]] = {}
for _ways in COUNTED:
    for _spelling in _ways:  # "oder" is a word ("their") and also a way to write "order": as typed, it is the first
        if _spelling not in WAYS or _spelling == max(_ways, key=_ways.get):
            WAYS[_spelling] = _ways
for _group in GROUPS:
    _ways = {w: (1 - GUESSED_MAIN) / (len(_group) - 1) for w in _group} | {_group[0]: GUESSED_MAIN}
    WAYS |= dict.fromkeys(_group, _ways)

STYLES = ("spelling", "short", "typo", "casual")
_WORD = re.compile(r"[A-Za-z']+|[^A-Za-z']+")


def _is_no(word: str) -> bool:
    """"na", or a word with it stuck on: "hobena" (will not be)."""
    return word in NEGATIVES or any(word.endswith(n) and len(word) - len(n) > 2 and word[:-len(n)] in WAYS
                                    for n in ("na", "nai", "ni", "nei"))


def _spellings(word: str) -> dict[str, float]:
    """Every way to write a word, itself included, with how much each is used."""
    if word in WAYS:
        return WAYS[word]
    for ending in ENDINGS:
        stem = word[: -len(ending)]
        if word.endswith(ending) and len(stem) > 2 and stem in WAYS:
            return {w + ending: n for w, n in WAYS[stem].items()}
    if len(word) < 4:
        return {word: 1}
    ways = {}
    for sound, other, share in SOUNDS:
        new = re.sub(sound, other, word, count=1)
        if new != word:
            ways[new] = share
    return {word: max(0.1, 1 - sum(ways.values()))} | ways


def _vowels(word: str) -> int:
    return sum(c in "aeiou" for c in word)


def _shorter(word: str) -> dict[str, float]:
    """Chat style: the word itself, and the ways people write it with fewer vowels ("amar" -> "amr")."""
    ways = _spellings(word)
    known = {w: n for w, n in ways.items() if len(w) < len(word) and _vowels(w) < _vowels(word)}
    if known:
        return {word: ways.get(word, 0)} | known
    inner = [i for i in range(1, len(word) - 1) if word[i] in "aeiou"]
    if len(word) < 4 or not inner or _vowels(word) < 2:
        return {}
    # A word without a known short form: one vowel goes, the first one most often, as in the real posts
    short = {}
    for n, i in enumerate(inner):
        new = word[:i] + word[i + 1:]
        short[new] = short.get(new, 0) + (.7 if n == 0 else .3 / (len(inner) - 1)) * SHORT_RARE
    return {word: 1 - SHORT_RARE} | short


def _slip(word: str, rng: random.Random) -> dict[str, float]:
    """One typing mistake, never in the first letter. Swapped and missed letters are the most common."""
    if len(word) < 4:
        return {}
    i = rng.randrange(1, len(word) - 1)
    kind = rng.choices(("swap", "miss", "twice", "key"), (4, 4, 2, 1))[0]
    if kind == "swap":
        return {word[:i] + word[i + 1] + word[i] + word[i + 2:]: 1}
    if kind == "miss":
        return {word[:i] + word[i + 1:]: 1}
    if kind == "twice":
        return {word[:i] + word[i] + word[i:]: 1}
    near = KEYS.get(word[i], "") if len(word) > 4 else ""  # in a short word this makes it unreadable
    return {word[:i] + rng.choice(near) + word[i + 1:]: 1} if near else {}


def _safe(old: str, new: str) -> bool:
    """A new spelling must not become a different word that we know."""
    if new == old or _is_no(new):
        return False
    if new in WAYS:
        return new in WAYS.get(old, ())
    return new not in OTHER_WORDS


def _pick(ways: dict, rng: random.Random):
    return rng.choices(list(ways), list(ways.values()))[0]


def _rewrite(text: str, style: str, rng: random.Random, keep: frozenset[str]) -> str:
    parts = _WORD.findall(text)
    options: dict[int, dict[str, float]] = {}  # the new spellings each word can get
    change: dict[int, float] = {}              # how often people write that word another way
    for i, part in enumerate(parts):
        word = part.lower()
        beside_digit = (i > 0 and parts[i - 1][-1].isdigit()) or (i + 1 < len(parts) and parts[i + 1][0].isdigit())
        # Order numbers, codes (AB-12), names and "not" words stay exactly as written
        if not part[0].isalpha() or beside_digit or word in keep or _is_no(word) or part.isupper():
            continue
        ways = {"spelling": lambda: _spellings(word), "short": lambda: _shorter(word), "typo": lambda: _slip(word, rng)}[style]()
        new = {w: n for w, n in ways.items() if _safe(word, w)}
        if new:
            options[i] = new
            change[i] = sum(new.values()) / (sum(new.values()) + ways.get(word, 0))
    if not options:
        return text
    if style == "spelling":  # each word changes as often as people change it, and at least one word does
        chosen = [i for i in options if rng.random() < change[i]] or [_pick(change, rng)]
    else:
        many = rng.randint(1, 2) if style == "typo" else _pick(SHORT_WORDS, rng)
        left = dict(change) if style == "short" else dict.fromkeys(options, 1)  # words people often shorten come first
        chosen = []
        while left and len(chosen) < many:
            chosen.append(_pick(left, rng))
            del left[chosen[-1]]
    for i in chosen:
        parts[i] = _pick(options[i], rng)
    return "".join(parts)


def _casual(text: str, rng: random.Random) -> str:
    where = rng.choice(("start", "end", "both"))
    line = text.rstrip(" ?.!")
    start = _pick(STARTS, rng) if where != "end" else ""
    end = _pick({w: n for w, n in ENDS.items() if w != start}, rng) if where != "start" else ""
    return f"{start} {line} {end}".strip()


def variants(text: str, style: str, count: int, seed: str, keep: list[str] | None = None) -> list[str]:
    """Up to `count` different versions of `text`. Fewer when the line is too short to give that many."""
    if style not in STYLES:
        raise ValueError(f"unknown style: {style}")
    rng = random.Random(f"{seed}|{style}|{text}")
    kept = frozenset(w for phrase in (keep or []) for w in re.findall(r"[a-z']+", phrase.lower()))
    found: list[str] = []
    for _ in range(count * 25):
        if len(found) >= count:
            break
        new = _casual(text, rng) if style == "casual" else _rewrite(text, style, rng, kept)
        if new != text and new not in found:
            found.append(new)
    return found
