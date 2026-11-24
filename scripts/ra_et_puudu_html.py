#!/usr/bin/env python3
"""puudu.tsv → <kaust>/ulevaade/puudu.html: kärbe, GT ja mudeli lugem kõrvuti, võõrad mudeliread punaselt;
ees välja jäetud (≥ 2 võõrast või tühik), siis ülevaatus (1 võõras, tühikuta).
  python3 scripts/ra_et_puudu_html.py <kaust> <ocr-kaust>"""
import csv, html, re, sys
from pathlib import Path

v, ok = Path(sys.argv[1]), Path(sys.argv[2])
e = html.escape
meta = {Path(r["failinimi"]).name: r["transkriptsioon"] for r in csv.DictReader(open(v / "metadata.csv", encoding="utf-8"))}
jata = {l.split("\t")[0] for l in open(v / "puudu_jata.tsv", encoding="utf-8")}
read = list(csv.DictReader(open(v / "puudu.tsv", encoding="utf-8"), delimiter="\t"))
read.sort(key=lambda r: (r["kärbe"] not in jata, r["kärbe"]))


def norm(l):
    l = re.sub(r"<[^>]+>", " ", l).lower().replace("ſ", "s").replace("¬", "")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", l)).strip()


with open(v / "ulevaade" / "puudu.html", "w", encoding="utf-8") as f:
    f.write("<!doctype html><meta charset=utf-8><title>ra_et puuduvad read</title><style>body{font:14px sans-serif;margin:1em}"
            ".k{display:flex;gap:1em;border-top:2px solid #999;padding:.8em 0}.k img{max-width:45vw;max-height:90vh}"
            "pre{white-space:pre-wrap;font:12px monospace;flex:1}.v{background:#fcc;color:#900}h2{font-size:15px}"
            ".j{color:#c00}.u{color:#a60}</style>"
            f"<h1>ra_et: transkribeerimata read</h1><p>{sum(r['kärbe'] in jata for r in read)} välja jäetud "
            f"(≥ 2 võõrast mudelirida või 1 + tühik ≥ 1,5 rida), {sum(r['kärbe'] not in jata for r in read)} ülevaatusele "
            "(1 võõras rida, tühikuta). Punane = mudeli rida, millele GT-s vastet pole.</p>")
    for r in read:
        k = r["kärbe"]; j = k in jata
        voorad = {re.sub(r"^\d\.\d\d ", "", x) for x in r["read"].split(" ‖ ")}
        mt = (ok / (Path(k).stem + ".txt")).read_text(encoding="utf-8")
        mh = "\n".join(f"<span class=v>{e(l)}</span>" if norm(l)[:60] in voorad else e(l) for l in mt.split("\n"))
        f.write(f"<h2 class={'j' if j else 'u'}>{'VÄLJA' if j else 'ülevaatus'} — {e(k)} · tühik {r['tühik']} · võõraid {r['võõraid']}</h2>"
                f"<div class=k><img loading=lazy src='../images/{e(k)}'><pre><b>GT</b>\n{e(meta.get(k, ''))}</pre>"
                f"<pre><b>mudel</b>\n{mh}</pre></div>")
print(f"→ {v / 'ulevaade/puudu.html'}")
