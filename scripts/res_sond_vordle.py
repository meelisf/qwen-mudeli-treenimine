#!/usr/bin/env python3
"""Resolutsioonisondi (scripts/res_sond.sh) võrdlus: CER pildieelarve kaupa.

Rühmad lähtepildi suuruse järgi — ≤5,12 MP lehed on KONTROLLRÜHM (eelarve 5,12M+
juures pilt ei muutu, vahe = müra). Võrdlus 5,12M sondijooksu vastu; lisaks
25.11 lähtejooks (`kurrent-20261124-Q8_0`) = korduvuse kontroll.

    venv/bin/python scripts/res_sond_vordle.py
"""
import csv
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path("data/kurrent_v7")
TAG = "kurrent-20261124-Q8_0"
ALUS = f"{TAG}-px5120k"
JOOKSUD = [(f"{TAG}", "25.11"), (f"{TAG}-px3072k", "3,07M"), (ALUS, "5,12M"),
           (f"{TAG}-px6553k", "6,55M"), (f"{TAG}-px8192k", "8,19M")]


def lae(nimi):
    p = ROOT / "eval" / nimi / "results.csv"
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return {r["failinimi"]: r for r in csv.DictReader(f)}


def ryhm(mp):
    return "a ≤5,12 MP (kontroll)" if mp <= 5.12 else "b 5,12–8,2 MP" if mp <= 8.2 else "c >8,2 MP"


tul = {n: lae(n) for n, _ in JOOKSUD}
tul = {n: t for n, t in tul.items() if t}
if ALUS not in tul:
    raise SystemExit(f"{ALUS} puudub")
lehed = sorted(set.intersection(*(set(t) for t in tul.values())))
mp = {}
for f in lehed:
    with Image.open(ROOT / f) as im:
        mp[f] = im.size[0] * im.size[1] / 1e6

nimed = [(n, s) for n, s in JOOKSUD if n in tul]
print(f"Lehti kõigis jooksudes: {len(lehed)}\n")


def tabel(votmed, pealkiri):
    print(f"{pealkiri:30} {'n':>3} " + " ".join(f"{s:>7}" for _, s in nimed))
    for k in votmed:
        fl = [f for f in lehed if k(f)[0]]
        if not fl:
            continue
        rida = [st.mean(float(tul[n][f]["cer"]) for f in fl) * 100 for n, _ in nimed]
        print(f"{k(fl[0])[1]:30} {len(fl):>3} " + " ".join(f"{x:6.2f}%" for x in rida))


# KOKKU + suurusrühmad
ryhmad = sorted({ryhm(mp[f]) for f in lehed})
tabel([lambda f: (True, "KOKKU (keskmine)")] +
      [lambda f, r=r: (ryhm(mp[f]) == r, r) for r in ryhmad], "rühm")

print("\nMediaan-CER:")
for r in ["KOKKU"] + ryhmad:
    fl = [f for f in lehed if r == "KOKKU" or ryhm(mp[f]) == r]
    print(f"  {r:28} " + " ".join(f"{st.median(float(tul[n][f]['cer']) for f in fl)*100:6.2f}%" for n, _ in nimed))

print("\nAllikate kaupa (keskmine CER):")
allikad = sorted({tul[ALUS][f]["allikas"] for f in lehed})
tabel([lambda f, a=a: (tul[ALUS][f]["allikas"] == a,
                       f"{a[:22]} ({st.median(mp[g] for g in lehed if tul[ALUS][g]['allikas'] == a):.0f}MP)")
       for a in allikad], "allikas (lähte-MP mediaan)")

# lehed, mis muutusid enim (5,12M → suurim eelarve)
suurim = nimed[-1][0]
if suurim != ALUS:
    d = sorted(lehed, key=lambda f: float(tul[suurim][f]["cer"]) - float(tul[ALUS][f]["cer"]))
    print(f"\nEnim paranenud ({nimed[-1][1]} vs 5,12M):")
    for f in d[:8]:
        print(f"  {float(tul[ALUS][f]['cer'])*100:6.1f} → {float(tul[suurim][f]['cer'])*100:6.1f}  {mp[f]:5.1f}MP  {f}")
    print("Enim halvenenud:")
    for f in d[-8:][::-1]:
        print(f"  {float(tul[ALUS][f]['cer'])*100:6.1f} → {float(tul[suurim][f]['cer'])*100:6.1f}  {mp[f]:5.1f}MP  {f}")
    # tsüklid / kärpimised: väljund ≫ GT
    for n, s in nimed:
        k = sum(1 for f in lehed if float(tul[n][f]["ratio"]) > 1.5)
        print(f"  ratio>1,5 (tsükkel?) {s}: {k}")

print("\nKiirus ja mälu:")
for n, s in nimed:
    rj = ROOT / "eval" / n / "run.json"
    r = json.loads(rj.read_text()) if rj.exists() else {}
    g = Path(f"logs/res-sond-{n}-gpu.txt")
    tipp = max((int(x) for x in g.read_text().split() if x.isdigit()), default=None) if g.exists() else None
    print(f"  {s:6} {r.get('s_per_lk', '?'):>5} s/lk   GPU tipp {tipp or '—'} MiB (koos trükiserveriga)")
