#!/usr/bin/env python3
"""Pilootide A/B/C võrdlus v7 holdoutil (SEIS §3.4m p 0d). Võrdlus A vastu (sama valim, sama retsept,
üks muutuja). Viitena v7 (19,7k lk) — pilootmudelid on sellest nõrgemad, ainult orientiiriks.

    venv/bin/python scripts/pilot_vordle.py
"""
import csv
import statistics as st
from pathlib import Path

E = Path("data/kurrent_v7/eval")
J = [("kurrent-20261124-Q8_0-px5120k", "v7"),
     ("kurrent-20261203-pilot-a-Q8_0", "A"), ("kurrent-20261203-pilot-b-Q8_0", "B"),
     ("kurrent-20261203-pilot-c-Q8_0", "C"),
     ("kurrent-20261203-pilot-a-e1-Q8_0", "A e1"), ("kurrent-20261203-pilot-b-e1-Q8_0", "B e1"),
     ("kurrent-20261203-pilot-c-e1-Q8_0", "C e1")]


def lae(n):
    p = E / n / "results.csv"
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return {r["failinimi"]: r for r in csv.DictReader(f)}


T = {s: lae(n) for n, s in J}
T = {s: t for s, t in T.items() if t}
S = list(T)
L = sorted(set.intersection(*(set(t) for t in T.values())))
cer = lambda s, f: float(T[s][f]["cer"])
print(f"Lehti kõigis: {len(L)}   jooksud: {', '.join(S)}\n")


def rida(nimi, fl):
    if fl:
        print(f"{nimi:30} {len(fl):>3} " + " ".join(f"{st.mean(cer(s, f) for f in fl)*100:6.2f}" for s in S))


print(f"{'':30} {'n':>3} " + " ".join(f"{s:>6}" for s in S))
rida("KOKKU keskmine", L)
rida("ilma leibniz_val", [f for f in L if "leibniz_val" not in f])
print(f"{'KOKKU mediaan':30} {len(L):>3} " + " ".join(f"{st.median(cer(s, f) for f in L)*100:6.2f}" for s in S))
print()
for a in sorted({T["A"][f]["allikas"] for f in L}):
    rida(a[:30], [f for f in L if T["A"][f]["allikas"] == a])

print("\nLehe tasemel vs A (>1 pp), ilma leibniz_val-ita:")
fl = [f for f in L if "leibniz_val" not in f]
for s in S:
    if s in ("A", "v7"):
        continue
    v = "A e1" if s.endswith("e1") else "A"
    d = [cer(s, f) - cer(v, f) for f in fl]
    print(f"  {s:5} vs {v:4}: parem {sum(x < -0.01 for x in d):3}  halvem {sum(x > 0.01 for x in d):3}  "
          f"keskm. {st.mean(d)*100:+.2f} pp")
for s in S:
    print(f"  tsükkel (ratio>1,5) {s}: {sum(1 for f in L if float(T[s][f]['ratio']) > 1.5)}")
