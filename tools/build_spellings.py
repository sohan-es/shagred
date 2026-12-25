"""Makes src/shagred/spellings.json: how often people used each spelling of a word.

The counts come from real Banglish posts in five open collections. Only words and counts are kept, never a post.

  MIT licence:
    BanglaTLit      https://huggingface.co/datasets/aplycaebous/BanglaTLit   each post also in Bangla script
    BnSentMix       https://huggingface.co/datasets/aplycaebous/BnSentMix    Facebook, YouTube and shops
  CC BY 4.0 licence, reviews from online shops (authors in docs/guide.md):
    EComReviews-BD  https://data.mendeley.com/datasets/77dpfy4h9p/1
    Bangla and Banglish E-Commerce Reviews      https://data.mendeley.com/datasets/n4n5y34p3s/1
    Multilabel Sentiment and Emotion Dataset    https://data.mendeley.com/datasets/rzjfg7t9kf/1

    python3 tools/build_spellings.py BanglaTLit_train.csv BnSentMix.csv \\
        Product_Reviews_Main.xlsx original_dataset.csv dataset.csv

Most words are found by lining up each BanglaTLit post with its Bangla text. Words that this misses, such as shop
words, are listed in PICKED: which spellings belong together was chosen by hand, how often each is used was counted.
BanglaTLit also has posts without Bangla text. They are not used, because many were written by a program.
"""

import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

MIN_USES = 12        # rarer words say too little about how people spell them
MIN_SPELLING = 3     # a spelling seen once or twice may be a slip
SKIP = {"sala", "shala", "bal", "baal", "koran"}  # rude words, and a holy name that is also a spelling of "koren"
PICKED_USES, PICKED_SPELLING = 8, 2
PICKED = """
delivery delevery delivary delevary dalivary delivari dalivery dellivery delevry delivare
cancel canel cansel cancle cencel
refund
return retun returan retan
order oder ordar ordr oreder
parcel parsel percel
seller sellar selar saler saller seler sealer sallar
rider raider
daraz daraj draz darraz darazz
quality qulity quaity qualiti
original orginal orjinal orginial
price prize prise praice peice pric
review rivew riview reviwe revew
voucher vouchar vaucher
recommended recommanded recomended
receive recive
intact intake intect inteck intec
fast farst
damage
biriyani biryani briyani biriany biriani
khabar khabr kabar
khawar khaoar khaowar
khawa khaoa khaowa
ferot firot
menu
dokan dukan
jama zama
juta zuta
shirt shart
kapor
product prodact prodakt prodect poduct produck produt pruduct prodict prodack produkt
discount
ticket tiket
doctor doptor docter doktor daktar
hospital haspatal
bill bil
transaction
customer customar coustomar
package pakage packege packeg
packaging pakaging packageing pakeging packeging pakazing pekeging packging
packing paking
charger cherger charjar chargar charjer crger
charge charg cherge chrg
battery bettery battary batary bettary
warranty warrenty waranty warenty
gari
train tren
launch lanch lonce
bike
rasta
bidyut bidut biddut
ajker ajkar aajker
sokal shokal
bikal bikel
joldi jaldi
pathate
pathano
pathiye
asheni aseni
osustho oshustho
baccha bacca bachha bachcha
chele
meye meya
rong rang
kalo
sada shada
mota
gorom garom
bag
market
hotel
restaurant resturent resturant restaurent
burger borger browger
pizza
chicken chiken
dim
dudh
mangsho mangso
nogod nagod nogot
cash
otp
khoroch khoros khoroj
jinis jinish zinis
question qustion
suggestion suggetion suggession
available avilable availabe
regular reguler ragular
perfect parfect
budget buget
family
waiting wating
extra ektra
country cuntry
tomake tumake tmk tomak tmke tomk tumak tomaka
moner
kheye kheya
khete khaite
porte
mathay mathai
gorib goriv
boka
lojja
arektu arektuu
asolei asholei
hothat hotat hotath
hosse hossa
hoise hoyse hoyese hoisa
dicche dicce
diyeche diyece diyese
peyechi peyeci payci payechi
gechi geci
legeche legece
shadhin shadin sadhin sadin swadhin shadhon
assalamualaikum assalamualikum assalamulaikum asalamualikum assalamulikum assalamualikom assalamualaikom
alhamdulillah alhumdulillah alhamdolillah alhamdulilah alhamdulilla
valo vhalo
vai vhai vaii
vaiya vhaiya baiya
chilo silo
balance blance blanche balence
recharge recharg reacharge recarge
payment peyment paymet pyment
service sarvice servise survice sirvice servis
address addreas
update updet
problem problm
"""
SHARED = {"oder"}  # "their", but in shop reviews it is "order", so for that word only those are counted

# A shop review is counted as Banglish when it has two of these words (one, if it is very short)
BANGLISH = set("""
valo vlo balo bhalo ache ase ace hobe hbe kore korte korlam korsi ami apni amar amr apnar apnader khub kub onek onk ektu
kichu kisu jonno jnno theke kinte nai chai cai ei eta aita eita oi keno kno kintu niye nia diye dia hoyeche hoise hoiche
hoye mone kotha bhai vai sathe moto jinish jinis taratari pawa peyechi paisi dekhe jodi tai porjonto ekhon akhon pari
paren lagbe lage lagse chilo silo cilo korbo korben nite nilam dile taka kothay sobai shobai
""".split())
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


def sheets(path, title):
    """The column with this title, from every sheet of an Excel file."""
    book, tag = zipfile.ZipFile(path), "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    texts = ["".join(t.text or "" for t in s.iter(tag + "t")) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]
    for name in book.namelist():
        if not name.startswith("xl/worksheets/sheet"):
            continue
        column = None
        for cell in ET.fromstring(book.read(name)).iter(tag + "c"):
            if cell.get("t") != "s":
                continue
            place, text = cell.get("r").rstrip("0123456789"), texts[int(cell.find(tag + "v").text)]
            if column is None and text.strip().lower() == title:
                column = place
            elif place == column:
                yield text
        if column is None:
            raise SystemExit(f"{path}: no column {title} in {name}")


def table(path, column, needs=None):
    """One column of a CSV file, only from rows that have something in the column `needs`."""
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            if not needs or (row[needs] or "").strip():
                yield row[column] or ""


def people(tlit, sentmix, ecom, absa, multilabel):
    """How often each word is used in all posts that people typed. The same post counts once."""
    used, seen, shop, in_shops = Counter(), set(), 0, Counter()
    for posts, is_shop in ((table(tlit, "text_transliterated", "text_bengali"), False), (table(sentmix, "Sentence"), False),
                           (sheets(ecom, "reviews"), True), (table(absa, "content"), True), (table(multilabel, "Review"), True)):
        read, before = 0, len(seen)
        for post in posts:
            read += 1
            post = post.strip().lower()
            words = re.findall(r"[a-z]+", post)
            if not words or post in seen or (is_shop and sum(w in BANGLISH for w in words) < (1 if len(words) < 6 else 2)):
                continue
            seen.add(post)
            shop += is_shop
            used.update(words)
            in_shops.update(w for w in words if is_shop and w in SHARED)
        print(f"read {read}, counted {len(seen) - before}")
    return used, in_shops, len(seen), shop


def picked(words, used, in_shops):
    """Adds the PICKED words. If the first spelling is known already, its word only gets the new spellings."""
    home = {s: w for w in words for s in w}
    for line in PICKED.split("\n"):
        if not line.strip():
            continue
        main, *others = line.split()
        if main in home:
            word = home[main]
            size = used[main] / word[main]  # that word was counted in fewer posts
            new = {s: used[s] for s in others if s not in home and used[s] >= PICKED_SPELLING}
            new |= {s: in_shops[s] for s in others if s in SHARED}
            for s in word:
                word[s] = round(word[s] * size)
            word |= new
        else:
            word = {s: used[s] for s in (main, *others) if s not in home and used[s] >= PICKED_SPELLING}
            if main not in word or sum(word.values()) < PICKED_USES:
                print(f"too rare in the posts: {main}")
                continue
            words.append(word)
            new = home[main] = word
        for s in new:
            home.setdefault(s, home[main])
    ordered = [dict(sorted(w.items(), key=lambda x: -x[1])) for w in words]
    return sorted(ordered, key=lambda w: -sum(w.values()))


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
    used, in_shops, all_posts, shop = people(*sys.argv[1:6])
    words = picked(clean(found), used, in_shops)
    OUT.write_text("[\n" + ",\n".join(json.dumps(w) for w in words) + "\n]\n", encoding="utf-8")
    print(f"{posts} posts lined up, {all_posts} posts counted ({shop} shop reviews), {len(words)} words, {sum(map(len, words))} spellings, {OUT.stat().st_size // 1024} KB")
