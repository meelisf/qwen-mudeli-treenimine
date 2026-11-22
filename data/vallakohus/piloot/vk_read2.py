import re, sys, json
from pathlib import Path
from collections import Counter
ALL = Path(".").resolve()
sys.path.insert(0, str(ALL.parents[1] / "aa_kant")); import klapi
VORM = re.compile(r"^(Aasta|Rasta|ja$|pääw\.?$|Num|bri$|järg|.*walla kohtu protokoll|Tähendused|18\d\d\.?$|\d{1,2}\.?$)", re.I)
kirjed = json.load(open("eaa2779_1_4_v2.json"))
kokku = Counter(); naited = []
for k in range(3, 9):
    R = " ".join(x["tekst"].replace("\n", " ") for x in kirjed if x["kaader"] and str(k) in [s.strip() for s in x["kaader"].split(",")])
    lehed = []
    for pool in "ab":
        p = ALL / "ocr" / f"k{k:02d}{pool}.txt"
        lehed.append((p.stem, [l for l in p.read_text().split("\n") if l.strip() and not VORM.match(l.strip())]))
    _, per, ed = klapi.kiri((f"k{k}", lehed, R))
    for nr, rr in per.items():
        for raw, seg, c in rr:
            b = "a ≤0.20" if c <= 0.2 else "b ≤0.35" if c <= 0.35 else "c ≤0.60" if c <= 0.6 else "d >0.60"
            kokku[b] += 1
            if nr == "k06a" and len(naited) < 16: naited.append(f"{c:.2f} | {raw[:42]!r:46} → {seg[:42]!r}")
n = sum(kokku.values())
print("ridu", n, {k: f"{v} ({100*v/n:.0f}%)" for k, v in sorted(kokku.items())})
print("\n".join(naited))
