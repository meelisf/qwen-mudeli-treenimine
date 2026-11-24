#!/usr/bin/env python3
"""ra_et kokkuvõte pärast mudelikontrolli: CER (kaalutud, kokku / holdout / treening / ajastu kaupa) + visuaalse
pistekontrolli leht.

  python scripts/ra_et_kokkuvote.py data/ra_et_lopp --kontroll data/ra_et/kontroll.tsv --ocr data/ra_et/ocr [--n 42]

Arvestab AINULT kärpeid, mis on <kaust>/metadata.csv-s (st lõplikus ehituses sees). CER = Σ lev / Σ |GT|
(tähemärgid, read tühikuga liidetud — sama mis ra_et_kontroll.py), lev = cer × |GT| kontroll.tsv-st.
→ <kaust>/kokkuvote.txt, <kaust>/ulevaade/piste.html (juhuvalim ajastute kaupa: pilt, GT <m> esiletõstetuna, mudeli lugem)
"""
import argparse, collections, csv, html, random, re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("kaust")
ap.add_argument("--kontroll", required=True)
ap.add_argument("--ocr", required=True)
ap.add_argument("--n", type=int, default=42)
ap.add_argument("--seed", type=int, default=11)
a = ap.parse_args()
v = Path(a.kaust)

meta = {Path(r["failinimi"]).name: r for r in csv.DictReader(open(v / "metadata.csv", encoding="utf-8"))}
holdout = {l.strip() for l in open(v / "holdout.txt", encoding="utf-8") if l.strip() and not l.startswith("#")}
dt = v / "dokumendid.tsv"  # vanemates testikaustades puudub
dok_ajastu = collections.defaultdict(lambda: "?", {r["dokument"]: r["ajastu"] for r in csv.DictReader(open(dt, encoding="utf-8"), delimiter="\t")} if dt.exists() else {})
karbe_dok = {r["kärbe"]: r["dokument"] for r in csv.DictReader(open(v / "karped.tsv", encoding="utf-8"), delimiter="\t")}
kontroll = {Path(r["kärbe"]).name: r for r in csv.DictReader(open(a.kontroll, encoding="utf-8"), delimiter="\t")}

puudu = [k for k in meta if k not in kontroll]
rida = []  # (kärbe, dok, ajastu, holdout, gt_pikkus, lev, cer, suhe)
for k, r in meta.items():
    if k not in kontroll:
        continue
    g = len(" ".join(r["transkriptsioon"].split("\n")))
    c = float(kontroll[k]["cer"])
    dk = karbe_dok[k]
    rida.append((k, dk, dok_ajastu[dk], k in holdout, g, c * g, c, float(kontroll[k]["pikkuse_suhe"])))


def kok(xs):
    if not xs:
        return "—"
    cs = sorted(x[6] for x in xs)
    return (f"{len(xs):5d} kärbet, {sum(x[4] for x in xs):7d} tähte: CER {sum(x[5] for x in xs) / sum(x[4] for x in xs) * 100:5.1f} % "
            f"(mediaan kärbeti {cs[len(cs) // 2] * 100:4.1f} %)")


out = [f"ra_et kokkuvõte — {v}", f"kärpeid metadata.csv-s {len(meta)}, kontrolliga {len(rida)}, kontrollita {len(puudu)}", "",
       "Mudel: kurrent-20261013 (8081), ENNE v7 treeningut", "",
       f"kõik      {kok(rida)}",
       f"treening  {kok([x for x in rida if not x[3]])}",
       f"holdout   {kok([x for x in rida if x[3]])}", "", "ajastu kaupa (kõik / holdout):"]
for aj in ["enne1870", "1600-1869", "1870-1899", "1900-1917", "1918-1940", "1941+", "?"]:
    xs = [x for x in rida if x[2] == aj]
    if xs:
        out.append(f"  {aj:10s} {kok(xs)}")
        h = [x for x in xs if x[3]]
        if h:
            out.append(f"  {'':10s} {kok(h)}  ← holdout")
out += ["", "holdout dokumendi kaupa:"]
for dk in sorted({x[1] for x in rida if x[3]}):
    out.append(f"  {dk[:45]:45s} {kok([x for x in rida if x[1] == dk])}")
out += ["", "suurim CER (sees olevad, 15):"]
for x in sorted(rida, key=lambda x: -x[6])[:15]:
    out.append(f"  {x[0]:45s} cer {x[6]:.2f} suhe {x[7]:.2f}")
(v / "kokkuvote.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

# pistekontroll: võrdselt ajastute kaupa, holdout välja (seda vaatab niikuinii hindamine)
rnd = random.Random(a.seed)
ryhm = collections.defaultdict(list)
for x in rida:
    if not x[3]:
        ryhm[x[2]].append(x)
for g in ryhm.values():
    rnd.shuffle(g)
valim = []
while len(valim) < a.n and any(ryhm.values()):
    for aj in sorted(ryhm):
        if ryhm[aj] and len(valim) < a.n:
            valim.append(ryhm[aj].pop())
e = html.escape


def gt_html(t):
    return re.sub(r"&lt;m&gt;(.*?)&lt;/m&gt;", r"<span class=m>&lt;m&gt;\1&lt;/m&gt;</span>", e(t))


with open(v / "ulevaade" / "piste.html", "w", encoding="utf-8") as f:
    f.write("<!doctype html><meta charset=utf-8><title>ra_et pistekontroll</title><style>body{font:14px sans-serif;margin:1em}"
            ".k{display:flex;gap:1em;border-top:2px solid #999;padding:.8em 0}.k img{max-width:45vw;max-height:90vh}"
            "pre{white-space:pre-wrap;font:12px monospace;flex:1}.m{background:#fd8;color:#840}h2{font-size:15px}</style>"
            f"<h1>ra_et visuaalne pistekontroll</h1><p>{len(valim)} juhuslikku sissejäänud treeningkärbet, ajastute kaupa võrdselt. "
            "Kontrolli: kas GT katab KOGU kärpe teksti, kas read on õiges järjekorras, kas <span class=m>&lt;m&gt;</span> on päriselt veeris.</p>")
    for i, x in enumerate(sorted(valim, key=lambda x: (x[2], x[0])), 1):
        m = Path(a.ocr) / (Path(x[0]).stem + ".txt")
        mt = m.read_text(encoding="utf-8") if m.exists() else "(lugem puudub)"
        f.write(f"<h2>{i}. {e(x[0])} — {e(x[1])} · ajastu {e(x[2])} · cer {x[6]:.2f} · suhe {x[7]:.2f}</h2>"
                f"<div class=k><img loading=lazy src='../images/{e(x[0])}'><pre><b>GT</b>\n{gt_html(meta[x[0]]['transkriptsioon'])}</pre>"
                f"<pre><b>mudel</b>\n{e(mt)}</pre></div>")
print(f"\npistekontroll: {len(valim)} → {v / 'ulevaade/piste.html'}")
