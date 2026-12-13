#!/usr/bin/env python3
"""Evali korratavuse kokkuvõte (käivita: ~/.venvs/vutt-bench/bin/python — edlib) (eval_korratavus.sh väljundist): data/kurrent_v8/eval/rep-{np4,seq}-{1,2,3}.

Mõõdab: lehe keskmine CER ja korpuse CER jooksu kaupa; jooksudevahelised erinevused (mitu lehte erineb,
väljundite redigeerimiskaugus GT pikkuse suhtes); suurimad kõikujad. → data/kurrent_v8/eval/korratavus.md
"""
import csv, itertools, statistics
from pathlib import Path

E = Path("data/kurrent_v8/eval")
JOOKSUD = [f"rep-{v}-{k}" for v in ("np4", "seq") for k in (1, 2, 3)]


def lev(a, b):
    import edlib                     # ~/.venvs/vutt-bench (põhi-venv-is pole)
    return edlib.align(a, b)["editDistance"] if a or b else 0


res, out = {}, {}
for j in JOOKSUD:
    if not (E / j / "results.csv").exists():
        continue
    res[j] = {r["failinimi"]: r for r in csv.DictReader(open(E / j / "results.csv", encoding="utf-8"))}
    out[j] = {p.stem: p.read_text(encoding="utf-8") for p in (E / j).glob("*.txt")}
md = ["# Evali korratavus — v8 tootmisserver :8081 (-np 4), 100 holdout-lehte, temperature 0\n",
      "np4 = 4 päringut korraga (nagu eval); seq = 1 korraga.\n",
      "| jooks | lehe keskm CER | korpuse CER | lehe mediaan |", "|---|---|---|---|"]
for j, r in res.items():
    c = [float(x["cer"]) for x in r.values()]
    korp = sum(float(x["cer"]) * int(x["gt_chars"]) for x in r.values()) / sum(int(x["gt_chars"]) for x in r.values())
    md.append(f"| {j} | {statistics.mean(c):.2%} | {korp:.2%} | {statistics.median(c):.2%} |")
md += ["", "| paar | lehti erineb | erinevus > 0,5 % GT-st | keskm |Δ lehe CER| |", "|---|---|---|---|"]
kõikuvad = {}
for a, b in itertools.combinations(res, 2):
    erin = suur = 0; dd = []
    for f, ra in res[a].items():
        s = Path(f).stem
        if s not in out[a] or s not in out[b]:
            continue
        if out[a][s] != out[b][s]:
            erin += 1
            if lev(out[a][s], out[b][s]) > 0.005 * int(ra["gt_chars"]):
                suur += 1
        dd.append(abs(float(ra["cer"]) - float(res[b][f]["cer"])))
    md.append(f"| {a} ↔ {b} | {erin} | {suur} | {statistics.mean(dd):.2%} |")
for f in next(iter(res.values())):
    v = [float(res[j][f]["cer"]) for j in res if f in res[j]]
    kõikuvad[f] = (max(v) - min(v), v)
md += ["", "## Suurim kõikumine (max − min lehe CER üle 6 jooksu)", "", "| leht | vahe | " + " | ".join(res) + " |",
       "|---|---|" + "---|" * len(res)]
for f, (d, v) in sorted(kõikuvad.items(), key=lambda x: -x[1][0])[:12]:
    md.append(f"| {Path(f).name[:45]} | {d:.1%} | " + " | ".join(f"{x:.1%}" for x in v) + " |")
(E / "korratavus.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
