#!/usr/bin/env python3
"""Pistekontrolli leht uuele allikale (v8, 07.12.2026; SEIS §3.4m p 3 / §3.4n etapp 3).

Tava (kasutaja 24.11): iga uus allikas läheb treeningusse alles pärast kasutaja silmaga ülevaatust.
Leht on ISESEISEV (pildid sees, base64) — kopeeri sülearvutisse ja ava brauseris:
  scp loss:Dokumendid/LLM/qwen3.5/data/<allikas>/piste.html .

Valim: --halvimad halvimat normaliseeritud CER-i järgi (kas raske käsi VÕI vigane GT) + --juhuslik juhuslikku
(teised lehed, seed 3407). Iga lehe juures: pilt, GT (<m>/<fw> esile tõstetud), v7 mudeli lugem, sõnadiff
(punane = ainult GT-s, roheline = ainult mudelis), CER. Mudelit pole neil lehtedel treenitud → CER on päris.
Märkeruut „välja" + lõpus kogutud nimekiri (kopeeri see vestlusesse / data/<allikas>/jata.txt-sse); linnukesed localStorage'is.

  venv/bin/python scripts/piste_html.py --allikas read_bozen [--halvimad 10] [--juhuslik 20]
Eeldab: scripts/gt_kontroll.py --data-dir data/<allikas> --prompt kurrent_v7 --ka-holdout on jooksnud.
"""
import argparse, base64, csv, difflib, html, io, random, re, statistics
from pathlib import Path

from PIL import Image

csv.field_size_limit(10 ** 9)
ap = argparse.ArgumentParser()
ap.add_argument("--allikas", required=True)
ap.add_argument("--nimi", default="kurrent-20261124-Q8_0")
ap.add_argument("--halvimad", type=int, default=10)
ap.add_argument("--juhuslik", type=int, default=20)
ap.add_argument("--markus", default="", help="allika teadaolevad küsimused lehe päisesse")
a = ap.parse_args()

D = Path("data") / a.allikas
K = D / "gt_kontroll" / a.nimi
gt = {Path(r["failinimi"]).name: r["transkriptsioon"] for r in csv.DictReader(open(D / "metadata.csv", encoding="utf-8"))}
tul = list(csv.DictReader(open(K / "tulemused.csv", encoding="utf-8")))
ho = {l.strip() for l in open(D / "holdout.txt", encoding="utf-8") if l.strip() and not l.startswith("#")}
src = (D / "SOURCE.txt").read_text(encoding="utf-8").splitlines()[0] if (D / "SOURCE.txt").exists() else ""

tul.sort(key=lambda r: -float(r["cer_norm"]))
halvimad = tul[:a.halvimad]
muud = tul[a.halvimad:]
juhuslik = random.Random(3407).sample(muud, min(a.juhuslik, len(muud)))
cers = [float(r["cer_norm"]) for r in tul]


def pilt(p):
    im = Image.open(p); im.thumbnail((1400, 1400)); b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def esile(t):
    t = html.escape(t)
    return re.sub(r"&lt;(/?)(m|fw|add)&gt;", r'<span class="tag">&lt;\1\2&gt;</span>', t)


def diff(g, h):
    gw, hw = re.sub(r"</?(?:m|fw|add)>", "", g).split(), re.sub(r"</?(?:m|fw|add)>", "", h).split()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, gw, hw, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(html.escape(" ".join(gw[i1:i2])))
        else:
            if i2 > i1:
                out.append(f'<del>{html.escape(" ".join(gw[i1:i2]))}</del>')
            if j2 > j1:
                out.append(f'<ins>{html.escape(" ".join(hw[j1:j2]))}</ins>')
    return " ".join(out)


osad = []
for silt, rid in (("Halvim CER", halvimad), ("Juhuslik", juhuslik)):
    osad.append(f"<h2>{silt} ({len(rid)})</h2>")
    for r in rid:
        n = r["failinimi"]; hyp = (K / "valjundid" / (Path(n).stem + ".txt")).read_text(encoding="utf-8")
        osad.append(
            f'<div class="leht" id="{html.escape(n)}"><h3><label><input type="checkbox" class="valja" value="{html.escape(n)}"> välja</label> '
            f'{html.escape(n)} — CER {float(r["cer_norm"]):.1%}, pikkuse suhe {r["ratio"]}'
            f'{" — <b>holdout</b>" if n in ho else ""}{" — " + html.escape(r["liik"]) if r["liik"] else ""}</h3>'
            f'<div class="rida"><img src="{pilt(D / "images" / n)}"><div><h4>GT</h4><pre>{esile(gt[n])}</pre>'
            f'<h4>v7 mudel</h4><pre>{esile(hyp)}</pre><h4>Sõnadiff</h4><p class="diff">{diff(gt[n], hyp)}</p></div></div></div>')

lk = ("<!doctype html><meta charset=utf-8><title>piste " + html.escape(a.allikas) + "</title><style>"
      "body{font:14px sans-serif;margin:1em;max-width:1800px}.rida{display:flex;gap:1em}.rida img{max-width:48%;height:auto;"
      "align-self:flex-start;border:1px solid #ccc}pre{white-space:pre-wrap;background:#f6f6f6;padding:.5em;margin:0}"
      ".tag{color:#06c;font-weight:bold}del{background:#fcc;text-decoration:none}ins{background:#cfc;text-decoration:none}"
      ".leht{border-top:2px solid #333;margin-top:1.5em}.diff{line-height:1.6}#kokku{position:sticky;bottom:0;background:#ffd;"
      "padding:.5em;border:1px solid #cc0}</style>"
      f"<h1>Pistekontroll: {html.escape(a.allikas)}</h1><p>{html.escape(src)}</p>"
      f"<p>Lehti {len(tul)}; normaliseeritud CER mediaan {statistics.median(cers):.1%}, 90. protsentiil "
      f"{sorted(cers)[int(.9 * len(cers))]:.1%}; kandidaate (gt_kontroll) {sum(1 for r in tul if r['liik'])}. "
      f"Mudel = tootmise v7 ({html.escape(a.nimi)}), neid lehti pole treeninud.</p>"
      f"<p><b>Küsimus:</b> kas GT vastab lehele (puuduvad read, vale järjekord, toimetaja lisandused, poolitus ¬)? "
      f"Märgi kehvad lehed „välja“; kui allikas tervikuna ei kõlba, ütle seda.</p>"
      + (f"<p><b>Teadaolev:</b> {html.escape(a.markus)}</p>" if a.markus else "")
      + "".join(osad)
      + '<div id="kokku">Välja märgitud: <code id="nimed">—</code> '
        '<button id="kop">Kopeeri</button> <small>(linnukesed jäävad brauserisse alles, salvestada ei pea)</small></div><script>'
        # linnukesed localStorage'isse (võti = allikas): lehe sulgemine/uuesti avamine ei kaota neid
        'const K="piste:' + html.escape(a.allikas) + '";'
        'const S=new Set(JSON.parse(localStorage.getItem(K)||"[]"));'
        'function uuenda(){const v=[...document.querySelectorAll(".valja:checked")].map(x=>x.value);'
        'localStorage.setItem(K,JSON.stringify(v));document.getElementById("nimed").textContent=v.length?v.join(" "):"—"}'
        'document.querySelectorAll(".valja").forEach(x=>{if(S.has(x.value))x.checked=true});uuenda();'
        'document.addEventListener("change",uuenda);'
        'document.getElementById("kop").onclick=()=>navigator.clipboard.writeText(document.getElementById("nimed").textContent);'
        '</script>')
(D / "piste.html").write_text(lk, encoding="utf-8")
print(f"{D / 'piste.html'}: {len(halvimad)} halvimat + {len(juhuslik)} juhuslikku; CER mediaan {statistics.median(cers):.1%}")
