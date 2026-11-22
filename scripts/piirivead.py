"""Segu-GT reapiiri vead: (1) sama sõna rea lõpus ja järgmise alguses (toores seda ei korda),
(2) sõna nihkunud üle reapiiri (toore rea viimane sõna = GT järgmise rea esimene vms),
(3) rea alguses/lõpus fragment (≤2 tähte), mida toores real pole.
    python piirivead.py <segmendid.json> <gt metadata.csv> <pildinime eesliide>

TÖÖTAB segu-GT-ga (toorread segmendid.json-ist, sama ridade arv). Tõlgendus (22.11):
- „kordus"/„nihe" = päris kandidaadid, aga enamik järelejäänuid on MUDELI enda kordus toores väljundis
  („die / die"), mille GT parandab — vaata toores vs GT kõrvuti enne, kui vigaseks nimetad;
- „fragment" on mürane (initsiaalid „C Garve", „Ew. W."); päris sõnatükid püüab ehitaja lopp_kontroll.
EI SOBI: VUTT-i teksti võrdlus vana toorkujuga rea indeksi järgi, kui ridade arv erineb (22.11 andis
8 valehäiret t9zd42 lehtedel) — siis joonda read enne sisu järgi.
"""
import csv, json, re, sys, unicodedata
csv.field_size_limit(10**9)


def f(w):
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", w).replace("ſ", "s").replace("y", "i").replace("j", "i").replace("c", "k")


def sonad(r):
    return [f(w) for w in re.sub(r"<[^>]+>", " ", r).split() if f(w)]


seg = json.load(open(sys.argv[1]))
pref = sys.argv[3]
leiud = {}
for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
    nimi = r["failinimi"].split("/")[-1]
    kood = nimi[len(pref):-4]
    d = seg.get(kood) or seg.get(str(int(kood)) if kood.isdigit() else kood)
    if not d:
        continue
    toores = [x[0] for x in d["read"]]
    gt = r["transkriptsioon"].split("\n")
    if len(toores) != len(gt):
        leiud.setdefault(nimi, []).append(("ridade arv", len(toores), len(gt))); continue
    T = [sonad(x) for x in toores]; G = [sonad(x) for x in gt]
    for i in range(len(G) - 1):
        a, b = G[i], G[i + 1]
        if a and b and a[-1] == b[0] and len(a[-1]) > 2 and not (T[i] and T[i + 1] and T[i][-1] == T[i + 1][0]):
            leiud.setdefault(nimi, []).append(("kordus", i + 1, gt[i][-30:], gt[i + 1][:30]))
        if T[i] and b and len(T[i][-1]) > 2 and T[i][-1] == b[0] and (not a or a[-1] != T[i][-1]):
            leiud.setdefault(nimi, []).append(("nihe →", i + 1, toores[i][-30:], gt[i + 1][:30]))
        if T[i + 1] and a and len(T[i + 1][0]) > 2 and T[i + 1][0] == a[-1] and (not b or b[0] != T[i + 1][0]):
            leiud.setdefault(nimi, []).append(("nihe ←", i + 1, gt[i][-30:], toores[i + 1][:30]))
    for i, (t, g) in enumerate(zip(T, G)):
        for w in (g[:1] + g[-1:]):
            if 0 < len(w) <= 2 and not w.isdigit() and w not in t and w not in ("u", "d", "h", "s", "e", "a", "in", "zu", "an", "um", "so", "da", "es", "er", "ob", "im", "ab", "am", "wo", "ja", "du", "st", "et"):
                leiud.setdefault(nimi, []).append(("fragment", i + 1, gt[i][:40])); break
from collections import Counter
print(sys.argv[2], "lehti vigadega", len(leiud), Counter(x[0] for v in leiud.values() for x in v))
for k, v in list(leiud.items())[:6]:
    print(" ", k, v[:3])
