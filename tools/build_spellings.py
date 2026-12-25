"""Makes src/shagred/spellings.json: how often people used each spelling of a word.

The counts come from BanglaTLit (https://huggingface.co/datasets/aplycaebous/BanglaTLit, MIT licence):
real Banglish posts, each with the same post in Bangla script. Only words and counts are kept, never a post.

    python3 tools/build_spellings.py BanglaTLit_train.csv
"""

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

MIN_USES = 12        # rarer words say too little about how people spell them
MIN_SPELLING = 3     # a spelling seen once or twice may be a slip
SKIP = {"sala", "shala", "bal", "baal", "koran"}  # rude words, and a holy name that is also a spelling of "koren"
OUT = Path(__file__).parent.parent / "src" / "shagred" / "spellings.json"


def pairs(path):
    """{Bangla word: how often each spelling was used}, from posts with as many Banglish words as Bangla words."""
    found, posts = defaultdict(Counter), 0
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            typed, bangla = (row["text_transliterated"] or "").split(), (row["text_bengali"] or "").split()
            if not typed or len(typed) != len(bangla):
                continue
            posts += 1
            for a, b in zip(typed, bangla):
                a = re.sub(r"^\W+|\W+$", "", a).lower()
                b = re.sub(r"^[^\w]+|[^\w\u0980-\u09ff]+$", "", b)
                if re.fullmatch(r"[a-z]+", a) and re.fullmatch(r"[\u0980-\u09ff]+", b):
                    found[b][a] += 1
    return found, posts


def bones(word):
    """The word's consonants, with sounds that people write in several ways made the same: bhalo, valo, vlo -> bl"""
    word = re.sub(r"^z", "j", word)
    for a, b in (("chh", "c"), ("ch", "c"), ("bh", "b"), ("v", "b"), ("ph", "f"), ("kh", "k"), ("gh", "g"), ("sh", "s"),
                 ("th", "t"), ("dh", "d"), ("jh", "j"), ("x", "ks"), ("z", "s"), ("q", "k")):
        word = word.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouyw]", "", word))


def one_apart(a, b):
    if abs(len(a) - len(b)) > 1:
        return False
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]


def clean(found):
    """Drops words that only stood in the same place (the two texts do not always line up)."""
    kept = {}
    for bangla, spelled in found.items():
        main = bones(spelled.most_common(1)[0][0])
        ok = {s: n for s, n in spelled.items() if s not in SKIP and n >= MIN_SPELLING and n * 100 >= sum(spelled.values())
              and (bones(s) == main or (len(main) > 2 and one_apart(bones(s), main)))}
        if sum(ok.values()) >= MIN_USES:
            kept[bangla] = ok
    # A spelling belongs to the word it is used for most: "kora" is one word, not also a spelling of "kore"
    owner = {}
    for bangla, spelled in kept.items():
        for s, n in spelled.items():
            if n > owner.get(s, ("", 0))[1]:
                owner[s] = (bangla, n)
    out = [{s: n for s, n in sorted(spelled.items(), key=lambda x: -x[1]) if owner[s][0] == bangla}
           for bangla, spelled in kept.items()]
    return sorted((w for w in out if w and "trickbd" not in w), key=lambda w: -sum(w.values()))


if __name__ == "__main__":
    found, posts = pairs(sys.argv[1])
    words = clean(found)
    OUT.write_text("[\n" + ",\n".join(json.dumps(w) for w in words) + "\n]\n", encoding="utf-8")
    print(f"{posts} posts, {len(words)} words, {sum(map(len, words))} spellings, {OUT.stat().st_size // 1024} KB")
