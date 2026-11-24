#!/usr/bin/env python3
"""Topelt-GT otsing: kärpe GT, kus sama tekst on kaks korda (kaks transkriptsioonikihti samast lehest).

Rida loetakse korduseks, kui samas GT-s on teine ≥ 15-täheline rida, mille normaliseeritud kaugus < 0,35
ja mis ei ole naaberrida. Osa = korduvate ridade tähemärgid / kõik. → <kaust>/topelt.tsv (osa kahanevalt)
  ~/.venvs/vutt-bench/bin/python scripts/ra_et_topelt.py data/ra_et_lopp
"""
import csv, sys
from pathlib import Path
import edlib

v = Path(sys.argv[1])
tul = []
for r in csv.DictReader(open(v / "metadata.csv", encoding="utf-8")):
    L = [l.replace("<m>", "").replace("</m>", "").strip() for l in r["transkriptsioon"].split("\n")]
    kord = 0
    for i, a in enumerate(L):
        if len(a) < 15:
            continue
        for j, b in enumerate(L):
            if abs(i - j) > 1 and len(b) >= 15 and abs(len(a) - len(b)) < 0.35 * len(a):
                if edlib.align(a, b, k=int(0.35 * len(a)))["editDistance"] >= 0:
                    kord += len(a)
                    break
    kokku = sum(len(x) for x in L) or 1
    tul.append((Path(r["failinimi"]).name, kord / kokku, len(L)))
tul.sort(key=lambda x: -x[1])
with open(v / "topelt.tsv", "w", encoding="utf-8") as f:
    f.write("kärbe\tosa\tridu\n")
    for t in tul:
        f.write(f"{t[0]}\t{t[1]:.2f}\t{t[2]}\n")
for p in (0.1, 0.2, 0.3, 0.5):
    print(f"osa ≥ {p}: {sum(1 for t in tul if t[1] >= p)}")
