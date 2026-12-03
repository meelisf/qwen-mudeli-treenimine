#!/usr/bin/env python3
"""Pilootandmestik (04.12.2026): kihitatud valim v7 treeningosast, holdout = v7 holdout.

Piloodid A/B/C (SEIS §2.8, §3.4m p 0c) võrdlevad retsepti muudatusi samal valimil:
  A = v7 retsept, B = + visual.merger LoRA, C = alusmudel Qwen3.5-9B-Base.
Valim on proportsionaalne allikate kaupa (sama jaotus mis v7-s), seed 3407, holdout välja.

    python3 scripts/build_kurrent_pilot.py [--n=2500]
    → data/kurrent_pilot/{metadata.csv, holdout.txt, images -> ../kurrent_v7/images}
"""
import csv
import os
import random
import sys
from collections import defaultdict
from pathlib import Path

N = 2500
for a in sys.argv[1:]:
    if a.startswith("--n="):
        N = int(a.split("=", 1)[1])

SRC = Path("data/kurrent_v7")
DST = Path("data/kurrent_pilot")

hold_rida = SRC.joinpath("holdout.txt").read_text(encoding="utf-8")
holdout = {os.path.basename(l.split("\t")[-1]) for l in hold_rida.splitlines()
           if l.strip() and not l.startswith("#")}

with open(SRC / "metadata.csv", encoding="utf-8", newline="") as f:
    rows = [r for r in csv.DictReader(f)
            if r["transkriptsioon"].strip() and os.path.basename(r["failinimi"]) not in holdout]

g = defaultdict(list)
for r in rows:
    g[r["allikas"]].append(r)

# proportsionaalne kvoot, suurima jäägi meetodiga täpselt N; iga allikas vähemalt 1
kokku = len(rows)
kvoot = {a: max(1, int(N * len(v) / kokku)) for a, v in g.items()}
jaak = sorted(g, key=lambda a: -(N * len(g[a]) / kokku - int(N * len(g[a]) / kokku)))
i = 0
while sum(kvoot.values()) < N:
    kvoot[jaak[i % len(jaak)]] += 1
    i += 1

rng = random.Random(3407)
valim = []
for a in sorted(g):
    v = sorted(g[a], key=lambda r: r["failinimi"])
    valim += rng.sample(v, min(kvoot[a], len(v)))
valim.sort(key=lambda r: r["failinimi"])

DST.mkdir(exist_ok=True)
with open(DST / "metadata.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["failinimi", "transkriptsioon", "allikas"])
    w.writeheader()
    for r in valim:
        w.writerow({k: r[k] for k in w.fieldnames})
(DST / "holdout.txt").write_text(f"# pilot: v7 holdout muutmata\n{hold_rida}", encoding="utf-8")
img = DST / "images"
if not img.exists():
    img.symlink_to("../kurrent_v7/images")

print(f"v7 treeningosa {kokku} lk → valim {len(valim)} lk, holdout {len(holdout)}")
for a in sorted(g, key=lambda a: -len(g[a])):
    print(f"  {a:30} {len(g[a]):5} → {kvoot[a]:4}")
