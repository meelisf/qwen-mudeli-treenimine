#!/usr/bin/env python3
"""Soome ringkonnakohtute protokollid (HF `SSamDav/finnish-court-records-sub500`, CC BY 4.0) → kurrendi GT (13.12.2026).

Allikas: National Archives of Finland, Renovated District Court Records (19. saj), PRHLT + Kansallisarkisto
(Quirós, Kallio, Vidal). 500 lehte, PAGE XML (Transkribus), rootsi + soome keel (kakskeelsed protokollid).

Regioonitüübid on PAGE-is selgesõnalised: `paragraph` (vasak / ainus leht), `paragraph_2` (kahelehepildi
parem leht), `marginalia`, `page-number`, `table`. Seega geomeetrilist rühmitust (ra_et_gt) pole vaja:
- kahelehepilt (`paragraph_2` olemas) → kaks kärbet; muu regioon läheb lehele oma keskpunkti x järgi,
  piir = `paragraph` parema ja `paragraph_2` vasaku serva keskpunkt (köitevahel kastid kattuvad);
- kärbe = lehe regioonide ümbriskast + väike varu, lõigatud piirist → naaberlehe ja päise read
  (GT-st puuduvad) jäävad välja; varu on väike, sest serval on naaberlehe ridu (kontrollitud pildil);
- `page-number` → `<fw>N</fw>` esimese reana (gt-stiil, ADR 0070); kahelehepildil on number tavaliselt
  ainult paremal lehel;
- `marginalia` → `<m>` read: regiooni read järjest esimese sellise põhirea ette, mille keskkõrgus on
  ≥ marginaali esimese rea keskkõrgus − ½ reasammu (gt-stiil: „samal kõrgusel või esimese allpool oleva
  rea ees"); kõik ülejäänud lõppu;
- interlineaarsed lisandused → `<add>` (sama reegel mis ra_et_gt / v6, ADR 0067);
- PAGE imageWidth/Height võivad olla vahetuses (koordinaadid pildi ruumis) → pildi järgi tagasi;
- `paragraph` tüübiga kitsas regioon põhiregioonist väljas = valesti märgitud veeris → `<m>`.

Välja (iga põhjus loendatakse, `valja.tsv`):
- olek ≠ GT (IN_PROGRESS, 98 lk);
- `table` / `table_2` regioon lehel (gt-stiil: tabelid välja; `table_2` = parema lehe tabel, 13.12 parandus);
- `gap` märgend mõnel real (GT-st puudub loetamatu tekst → õpetaks vahele jätma);
- ≥ --max-korval (8) kõrvuti asetsevat põhirida: märgistamata tabel või kõrvuti allkirjad;
- tühi põhitekst.
`unclear` jääb (transkribeerija lugem on olemas).

Teisendused (gt-stiil + `kurrent_kuju.yhtlusta`):
- `SS` paragrahvimärgi asemel → `§` (pildil `§46`; transkribeerija kirjutas `SS 46.`, `SS. 47.`, `SS: 30.`);
- pehme sidekriips U+00AD ja U+009D maha;
- rea lõpu `-`/`=` tähe järel → `¬` (GT kannab juba valdavalt `¬`).

Holdout: terved dokumendid (failinime tüvi ilma viimase numbrita), --holdout-dok tükki, seemne järgi.

  venv/bin/python -I scripts/fin_kohtud_gt.py --valja data/fin_kohtud [--holdout-dok 4] [--varu 0.006] [--limit N]

Väljund: <valja>/{metadata.csv, holdout.txt, karped.tsv, valja.tsv, images/, ulevaade/index.html}
"""
import argparse
import collections
import csv
import glob
import html
import io
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_kurrent_v6 import lisa_add  # noqa: E402
from kurrent_kuju import yhtlusta  # noqa: E402
from ra_et_gt import interlineaarsed  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
NS_RE = re.compile(r"^\{[^}]+\}")
ALLIKAS = "fin_kohtud"
KOKKU = collections.Counter()   # lehe_tekst-i loendurid (teisendused, mida tasub aruandes näha)


def loc(t):
    return NS_RE.sub("", t)


def pts(s):
    return [tuple(map(float, p.split(","))) for p in (s or "").split()]


def puhasta(t):
    t = t.replace("­", "").replace("\u009d", "")
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\bSS(?=[.:]?\s*\d)", "§", t)              # „SS 46." / „SS. 47." / „SS: 30." → §
    t = re.sub(r"(?<=[^\W\d_])[-=⸗]$", "¬", t)
    return t


def loe(s):
    """→ (olek, W, H, regioonid[{id, tyyp, read[(tekst, polügoon)], alus[], kast, gap}]) lugemisjärjekorras."""
    r = ET.fromstring(s)
    olek, W, H, ro, regs = None, None, None, [], {}
    for el in r.iter():
        t = loc(el.tag)
        if t == "TranskribusMetadata":
            olek = el.get("status")
        elif t == "Page":
            W, H = float(el.get("imageWidth")), float(el.get("imageHeight"))
        elif t == "RegionRefIndexed":
            ro.append((int(el.get("index", 0)), el.get("regionRef")))
        elif t in ("TextRegion", "TableRegion"):
            tyyp = el.get("type") or (re.findall(r"type:([\w-]+)", el.get("custom") or "") or ["?"])[0]
            if t == "TableRegion":
                tyyp = "table"
            read, alus, gap, kast_poly = [], [], False, []
            for ch in el:
                if loc(ch.tag) == "Coords":
                    kast_poly = pts(ch.get("points"))
            for tl in el.iter():
                if loc(tl.tag) != "TextLine":
                    continue
                if "gap" in (tl.get("custom") or ""):
                    gap = True
                poly, tekst, a = [], "", None
                for ch in tl:
                    if loc(ch.tag) == "Coords":
                        poly = pts(ch.get("points"))
                    elif loc(ch.tag) == "Baseline":
                        bp = pts(ch.get("points"))
                        a = sum(y for _, y in bp) / len(bp) if bp else None
                    elif loc(ch.tag) == "TextEquiv":
                        u = next((x for x in ch if loc(x.tag) == "Unicode"), None)
                        tekst = puhasta(((u.text if u is not None else "") or "").replace("\r", ""))
                if tekst and poly:
                    read.append((tekst, poly))
                    alus.append(a if a is not None else max(y for _, y in poly))
            pp = [p for _, poly in read for p in poly] or kast_poly
            if pp:
                xs = [x for x, _ in pp]; ys = [y for _, y in pp]
                regs[el.get("id")] = {"id": el.get("id"), "tyyp": tyyp, "read": read, "alus": alus,
                                      "kast": [min(xs), min(ys), max(xs), max(ys)], "gap": gap}
    jrk = [rid for _, rid in sorted(ro) if rid in regs]
    jrk += [rid for rid in regs if rid not in jrk]
    return olek, W, H, [regs[x] for x in jrk]


def lehed(regs):
    """Regioonid lehtedeks: [(nimi, [regioonid], (x_min, x_max) piir)]."""
    p1 = [r for r in regs if r["tyyp"] == "paragraph"]
    p2 = [r for r in regs if r["tyyp"] == "paragraph_2"]
    if not p2 or not p1:
        return [("a", regs, (None, None))]
    piir = (max(r["kast"][2] for r in p1) + min(r["kast"][0] for r in p2)) / 2
    vasak = [r for r in regs if (r["kast"][0] + r["kast"][2]) / 2 < piir]
    parem = [r for r in regs if (r["kast"][0] + r["kast"][2]) / 2 >= piir]
    return [("a", vasak, (None, piir)), ("b", parem, (piir, None))]


def keskel(poly):
    ys = [y for _, y in poly]
    return (min(ys) + max(ys)) / 2


def korvuti_ridu(read):
    """Põhiteksti read, millel on samal kõrgusel (y-kattuvus ≥ 50 %) horisontaalselt eraldi kõrvalrida.
    Märgistamata tabel (Iitin_1856-1858_17_a) ja kõrvuti allkirjad (Juvan_1862-1865_14_a) annavad ≥ 8;
    proosa 0–6 (13.12, 589 kärbet)."""
    k = []
    for _, p in read:
        xs = [x for x, _ in p]; ys = [y for _, y in p]
        k.append((min(xs), min(ys), max(xs), max(ys)))
    n = 0
    for i, a in enumerate(k):
        for j, b in enumerate(k):
            if i != j and min(a[3], b[3]) - max(a[1], b[1]) >= 0.5 * min(a[3] - a[1], b[3] - b[1]) \
                    and (a[2] < b[0] or b[2] < a[0]):
                n += 1; break
    return n


def lehe_tekst(regs, max_korval=8):
    """→ (read[str], loend{fw, m, add}) või (None, põhjus)."""
    pohi = [r for r in regs if r["tyyp"] in ("paragraph", "paragraph_2")]
    marg = [r for r in regs if r["tyyp"] == "marginalia"]
    # „paragraph" tüübiga veeris: kitsas (< 40 % laiima põhiregiooni laiusest) ja x-is valdavalt väljaspool
    # (Kiteen_1864-1868_11 all vasakul „Andra uppbudet å 1/2", 13.12) → marginaal
    if len(pohi) > 1:
        lai = max(pohi, key=lambda r: r["kast"][2] - r["kast"][0])
        L0, L1 = lai["kast"][0], lai["kast"][2]
        for r in [r for r in pohi if r is not lai]:
            x0, x1 = r["kast"][0], r["kast"][2]
            sees = max(0, min(x1, L1) - max(x0, L0))
            if x1 - x0 < 0.4 * (L1 - L0) and sees < 0.3 * (x1 - x0):
                pohi.remove(r); marg.append(r); KOKKU["paragraph→marginaal"] += 1
    nr = [r for r in regs if r["tyyp"] == "page-number"]
    muu = [r for r in regs if r["tyyp"] not in ("paragraph", "paragraph_2", "marginalia", "page-number")]
    if muu:
        pohi += [r for r in muu if not r["tyyp"].startswith("table")]          # tundmatu tüüp → põhitekst (loendatakse)
    if not any(r["read"] for r in pohi):
        return None, "põhitekst tühi"
    kr = korvuti_ridu([rl for r in pohi for rl in r["read"]])
    if kr >= max_korval:
        return None, f"kõrvuti read ≥ {max_korval} (märgistamata tabel / allkirjad)"
    loend = collections.Counter()
    read = []                                                     # (keskkõrgus, tekst)
    for r in pohi:
        idx = list(range(len(r["read"])))
        lisad = interlineaarsed(r, idx)
        lisatud = {i for i, _, _, _ in lisad}
        per_b = collections.defaultdict(list)
        for i, b, cx, bx in lisad:
            per_b[b].append((r["read"][i][0], cx, bx, None))
        for i in idx:
            if i in lisatud:
                continue
            t = r["read"][i][0]
            if per_b.get(i):
                t = lisa_add(t, per_b[i]); loend["add"] += len(per_b[i])
            read.append((keskel(r["read"][i][1]), t))
    samm = sorted(b[0] - a[0] for a, b in zip(read, read[1:]) if b[0] > a[0])
    samm = samm[len(samm) // 2] if samm else 50
    for r in marg:                                                # lugemisjärjekorras ülalt alla
        if not r["read"]:
            continue
        y0 = keskel(r["read"][0][1])
        k = next((j for j, (y, t) in enumerate(read) if not t.startswith("<m>") and y >= y0 - samm / 2), len(read))
        uued = [(y0, f"<m>{t}</m>") for t, _ in r["read"]]
        read[k:k] = uued; loend["m"] += len(uued)
    out = [t for _, t in read]
    nrt = " ".join(t for r in nr for t, _ in r["read"]).strip()
    if nrt:
        out.insert(0, f"<fw>{nrt}</fw>"); loend["fw"] += 1
    return [yhtlusta(t) for t in out], loend


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--valja", default="data/fin_kohtud")
    ap.add_argument("--holdout-dok", type=int, default=4)
    ap.add_argument("--varu", type=float, default=0.006, help="kärpevaru, osa pildi pikemast küljest")
    ap.add_argument("--seed", type=int, default=3407)
    ap.add_argument("--max-korval", type=int, default=8, help="kõrvuti põhiridu, millest alates kärbe välja")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    O = Path(a.valja); (O / "images").mkdir(parents=True, exist_ok=True); (O / "ulevaade").mkdir(exist_ok=True)

    rows = []
    for f in sorted(glob.glob("data/raw_xml/finnish_court/data/*.parquet")):
        rows += pq.read_table(f).to_pylist()
    if a.limit:
        rows = rows[:a.limit]
    dok = lambda fn: re.sub(r"_\d+$", "", fn)
    dokid = sorted({dok(r["filename"]) for r in rows})
    random.Random(a.seed).shuffle(dokid)
    holdout_dok = set(dokid[:a.holdout_dok])

    meta, karped, valja, hold, kaardid = [], [], [], [], []
    kokku = collections.Counter()
    for r in rows:
        fn = r["filename"]
        olek, W, H, regs = loe(r["alto"])
        if olek != "GT":
            valja.append((fn, "", f"olek {olek}")); continue
        if any(x["tyyp"].startswith("table") for x in regs):            # ka „table_2" (parem leht)
            valja.append((fn, "", "tabel")); continue
        if any(x["gap"] for x in regs):
            valja.append((fn, "", "gap (GT-st puudub tekst)")); continue
        im = Image.open(io.BytesIO(r["image"]["bytes"])).convert("RGB")
        if (im.width > im.height) != (W > H):
            # PAGE imageWidth/Height vahetuses, koordinaadid pildi ruumis (Kiteen_1864-1868_11, 13.12)
            W, H = H, W; kokku["vahetatud_mõõdud"] += 1
        s = im.width / W
        varu = a.varu * max(W, H)
        for nimi, lregs, (xmin, xmax) in lehed(regs):
            read, loend = lehe_tekst(lregs, a.max_korval)
            if read is None:
                valja.append((fn, nimi, loend)); continue
            xs = [p for x in lregs for p in (x["kast"][0], x["kast"][2])]
            ys = [p for x in lregs for p in (x["kast"][1], x["kast"][3])]
            x0, y0, x1, y1 = min(xs) - varu, min(ys) - varu, max(xs) + varu, max(ys) + varu
            if xmin is not None:
                x0 = max(x0, xmin)
            if xmax is not None:
                x1 = min(x1, xmax)
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
            kast = tuple(int(round(v * s)) for v in (x0, y0, x1, y1))
            pilt = f"{ALLIKAS}_{fn}_{nimi}.jpg"
            im.crop(kast).save(O / "images" / pilt, quality=92)
            tekst = "\n".join(read)
            meta.append({"failinimi": f"images/{pilt}", "transkriptsioon": tekst, "allikas": ALLIKAS})
            if dok(fn) in holdout_dok:
                hold.append(f"images/{pilt}")
            karped.append((pilt, fn, nimi, *kast, len(read), loend.get("m", 0), loend.get("add", 0), loend.get("fw", 0)))
            kokku.update(loend); kokku["lehti"] += 1
            # ülevaade: vähendatud kaader kastiga + kärbe + GT
            if len(kaardid) < 400:
                pv = im.copy(); d = ImageDraw.Draw(pv)
                kol = {"paragraph": "blue", "paragraph_2": "green", "marginalia": "orange", "page-number": "red"}
                for x in regs:
                    d.rectangle([v * s for v in x["kast"]], outline=kol.get(x["tyyp"], "black"), width=6)
                d.rectangle(kast, outline="magenta", width=10)
                pv.thumbnail((900, 900)); pv.save(O / "ulevaade" / f"k_{pilt}", quality=75)
                kaardid.append((pilt, fn, nimi, tekst))
    with open(O / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["failinimi", "transkriptsioon", "allikas"]); w.writeheader(); w.writerows(meta)
    (O / "holdout.txt").write_text("\n".join(hold) + "\n", encoding="utf-8")
    with open(O / "karped.tsv", "w", encoding="utf-8") as f:
        f.write("pilt\tfail\tleht\tx0\ty0\tx1\ty1\tridu\tm\tadd\tfw\n")
        for k in karped:
            f.write("\t".join(map(str, k)) + "\n")
    with open(O / "valja.tsv", "w", encoding="utf-8") as f:
        f.write("fail\tleht\tpõhjus\n")
        for v in valja:
            f.write("\t".join(map(str, v)) + "\n")
    with open(O / "ulevaade" / "index.html", "w", encoding="utf-8") as f:
        f.write("<meta charset=utf-8><style>body{font-family:sans-serif}.k{display:flex;gap:12px;border-bottom:2px solid #999;"
                "padding:8px}img{max-height:880px}pre{white-space:pre-wrap;font-size:14px;max-width:700px}"
                ".m{color:#c60}.fw{color:#c00}.add{color:#080}</style>\n<h1>Soome kohtud — kärped ja GT</h1>"
                "<p>Vasakul kaader: sinine/roheline = põhitekst, oranž = marginaal, punane = lk-number, lilla = kärbe.</p>\n")
        for pilt, fn, nimi, tekst in kaardid:
            t = html.escape(tekst)
            t = re.sub(r"&lt;m&gt;(.*?)&lt;/m&gt;", r'<span class=m>&lt;m&gt;\1&lt;/m&gt;</span>', t)
            t = re.sub(r"&lt;fw&gt;(.*?)&lt;/fw&gt;", r'<span class=fw>&lt;fw&gt;\1&lt;/fw&gt;</span>', t)
            t = re.sub(r"&lt;add&gt;(.*?)&lt;/add&gt;", r'<span class=add>&lt;add&gt;\1&lt;/add&gt;</span>', t)
            f.write(f'<div class=k id="{pilt}"><div><b>{fn} {nimi}</b><br><img src="k_{pilt}"></div>'
                    f'<img src="../images/{pilt}"><pre>{t}</pre></div>\n')
    pohjused = collections.Counter(v[2] for v in valja)
    print(f"lehti (kärpeid) {kokku['lehti']}, holdout {len(hold)} ({len(holdout_dok)} dok), ridu {sum(len(m['transkriptsioon'].splitlines()) for m in meta)}")
    print(f"<m> ridu {kokku['m']}, <add> {kokku['add']}, <fw> {kokku['fw']}")
    print("välja:", dict(pohjused))
    print("parandused:", {"vahetatud PAGE mõõdud": kokku["vahetatud_mõõdud"], **dict(KOKKU)})


if __name__ == "__main__":
    main()
