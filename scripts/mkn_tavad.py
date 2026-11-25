"""Herrnhuti test (data/mkn_test): CER ilma transkriptsioonitavade erinevusteta, mudelite võrdluseks.

eval_kurrent.py CER sisaldab vahesid, mis on TAVA, mitte lugemisviga (mõõdetud 24.11, tootmismudel):
GT ¬/⸗ vs mudel - / =, I–J (GT „Jhr", mudel „Ihr"), ‘ vs ', GT jooksev päis „No: X. Der Gem. …",
mida mudel ei kirjuta. Siin need samastatakse. Märgikaalutud, tühikud kokku.

  python scripts/mkn_tavad.py kurrent-20261013-Q8_0 <v7-nimi>
"""
import csv, re, sys
import editdistance
sys.path.insert(0, "scripts")
from lyhend_makron import makroniks

csv.field_size_limit(10 ** 7)
D = "data/mkn_test"


def tavad(t):
    t = makroniks(t)[0].replace("ſ", "s")
    t = re.sub(r"[¬⸗=\-](?=\s|$)", "-", t)
    t = re.sub(r"(?<=\w)[⸗=](?=\w)", "-", t)
    t = re.sub(r"[‘’ʼ´`]", "'", t)
    t = re.sub(r"\bJ(?=[^aeiouäöü\W])", "I", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = "\n".join(l for l in t.splitlines() if not re.match(r"\s*No:", l))
    return " ".join(t.split())


gt = {r[0].split("/")[1][:-4]: r[1] for r in csv.reader(open(f"{D}/metadata.csv")) if r[0] != "failinimi"}
for mudel in sys.argv[1:]:
    E = L = 0
    for k, g in gt.items():
        a, b = tavad(g), tavad(open(f"{D}/eval/{mudel}/{k}.txt", encoding="utf-8").read())
        E += editdistance.eval(a, b); L += len(a)
    print(f"{mudel:40s} CER (tavad samastatud) {E / L:.2%}")
