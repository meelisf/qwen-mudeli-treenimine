#!/usr/bin/env python3
"""Rahvusarhiivi et_handwriting_complete (HF, CC0) → kurrendi GT allikas KÄRBITUD piltidega (23.11.2026).

Miks kärbe: kaadrid on avatud toimiku fotod, kus on mitu kattuvat lehte; GT-st puuduvad vene tekst,
templid ja osaliselt kaetud lehed. Terve kaader õpetaks mudelile teksti vahele jätmist.

Masinkiri välja: kärbe jääb vahele, kui mõne tema regiooni (või rühma) laius/täht CV < --masinkiri-cv.

--vahe 0.01 (23.11, test 40 dok): 0.02 liitis avatud raamatu kaks lehekülge ühte kärpesse, kus mudel valis
vahel vale lehekülje enne (EAA.3704.1.4 lk 5) — 0.01 eraldab 12/79 kaadril.

Tabelid ja veerised välja (kasutaja otsus 23.11; konventsioon VUTT-i issue'na): rühm jagatakse
regioonide x-tühikute kohalt veergudeks — 2 veergu (leheküljed, veeris + tekst) = eraldi kärped, ≥ 3 = tabel.
Veerus: kõrvuti ridade osa (tabeli_osa) ≥ --tabel → välja (tabel ühe regiooni sees, veerisega paigutus —
RA GT-s veeris EI OLE <m>-is, meie kurrendi GT-s on → vastukäiv signaal); kitsas veerg < --min-laius välja.
Mõõdetud 23.11 (test 40+15 dok): proosa 0,00–0,21, tabelid 0,41–0,88, jagamatu lehepaar 0,8–1,0.

Veeris → <m> (23.11, kasutaja: veerisega lehed on head marginaalia kandidaadid): regioonid klassifitseerib
v6 tuvastus (scripts/veeris_tuvastus.py analyysi); veerise read <m>…</m>-ina peremehe ploki sisse esimese
allpool oleva põhirea ette — sama mis build_kurrent_v6.py, et RA ja v6 GT oleks ühel kujul. Veerujaotus
ja kõrvuti ridade osa arvutatakse AINULT põhitekstist. Naaberleht → read välja. v6 väljajätureeglid:
ploki sees mitte-numbriline veerisekandidaat, veeris > ½ põhitekstist (rööptekst), veerises ≥ 15 rida
ja > 40 % numbrid. Ülevaates veerise read oranžid.

Ajaline kallutus (kasutaja 23.11: eelista varasemat): --lehti-ajastu annab lehtede arvu dokumendist ajastu
järgi; ajastu = dokumendi GT aastaarvude mediaan (metaandmetes aastat pole). Väljund dokumendid.tsv.

Kuidas: lehe TextRegion'id (ridade polügoonide ümbriskast) rühmitatakse ruumiliselt — kastid laiendatakse
--vahe võrra (osa pildi pikemast küljest) ja kattuvad liidetakse. Iga rühm = üks kärbe + tema read
lugemisjärjekorras. Koordinaadid skaleeritakse PAGE imageWidth/Height → tegeliku pildi suurus.

Töökäik: ehitus → ra_et_kontroll.py (mudel 8081) → ehitus uuesti --jata <valja>/jata.tsv (lugemid vahemälus).

  venv/bin/python -I scripts/ra_et_gt.py data/raw_xml/ra_et_complete/Estonian.parquet --valja data/ra_et \\
      [--fondid EAA,ERA] [--test-dok 12 --lehti 2] [--holdout-dok 4] [--vahe 0.01] [--varu 0.012] [--min-ridu 5] [--masinkiri-cv 0.03] [--jata jata.tsv]

Väljund: <valja>/{metadata.csv, holdout.txt, karped.tsv, images/, ulevaade/index.html}
ulevaade: vähendatud kaader kärpekastidega (roheline = kärbe, sinine = GT read, punane = vahele jäetud: põhjus kirjas — vähe ridu, masinkiri, tabel, kõrvuti read, kitsas veerg)
+ kärbe + GT. Seal otsustad, kas kärpereegel kõlbab; siis page_gt.py-laadne --kontroll eraldi.
"""
import argparse, collections, csv, html, io, random, re, sys, xml.etree.ElementTree as ET
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_kurrent_v6 import lisa_add  # noqa: E402  — sama lisamiskoha reegel mis v6 (ADR 0067)

Image.MAX_IMAGE_PIXELS = None
NS_RE = re.compile(r"^\{[^}]+\}")


def loc(t):
    return NS_RE.sub("", t)


def pts(s):
    return [tuple(map(float, p.split(","))) for p in (s or "").split()]


def loe_page(s):
    """→ (olek, W, H, regioonid[{id, read[(tekst, polügoon)], kast}]) lugemisjärjekorras."""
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
        elif t == "TextRegion":
            read, alusjooned = [], []
            for tl in el:
                if loc(tl.tag) != "TextLine":
                    continue
                poly, tekst, alus = [], "", None
                for ch in tl:
                    if loc(ch.tag) == "Coords":
                        poly = pts(ch.get("points"))
                    elif loc(ch.tag) == "Baseline":
                        bp = pts(ch.get("points"))
                        alus = sum(y for _, y in bp) / len(bp) if bp else None
                    elif loc(ch.tag) == "TextEquiv":
                        u = next((x for x in ch if loc(x.tag) == "Unicode"), None)
                        tekst = re.sub(r"\s+", " ", ((u.text if u is not None else "") or "").replace("\r", "")).strip()
                if tekst and poly:
                    # kurrendi kuju: reavahetuse poolitus = ¬ (GT-s tähe järel „-"; tühiku/punkti järel on päris kriips)
                    tekst = re.sub(r"(?<=[^\W\d_])[-=⸗]$", "¬", tekst)
                    read.append((tekst, poly)); alusjooned.append(alus if alus is not None else max(y for _, y in poly))
            if read:
                xs = [x for _, p in read for x, _ in p]; ys = [y for _, p in read for _, y in p]
                regs[el.get("id")] = {"id": el.get("id"), "read": read, "alus": alusjooned, "kast": [min(xs), min(ys), max(xs), max(ys)]}
    jrk = [rid for _, rid in sorted(ro) if rid in regs]
    jrk += [rid for rid in regs if rid not in jrk]
    return olek, W, H, [regs[x] for x in jrk]


def laius_cv(read, min_pikkus=15, min_ridu=5):
    """Masinkirja tunnus: rea laius / tähemärke on monospace-kirjal ridade lõikes ~konstantne.
    Mõõdetud 23.11 (ra_et_test1): masinkiri 0,015, käekiri ≥ 0,043. None = liiga vähe pikki ridu.
    min_ridu=5: kitsas tabelilahter (3–4 käsitsi rida, igaüks täis laiuses) andis valepositiivse 0,004.
    Ei taba: masin- ja käekiri SAMAS regioonis (EAA.4614.2.400 lk 85, CV 0,30)."""
    q = []
    for t, p in read:
        if len(t) >= min_pikkus:
            xs = [x for x, _ in p]; q.append((max(xs) - min(xs)) / len(t))
    if len(q) < min_ridu:
        return None
    m = sum(q) / len(q)
    return (sum((x - m) ** 2 for x in q) / len(q)) ** 0.5 / m


# ajastu = dokumendi GT-s esinevate aastaarvude mediaan (≥ 3 aastaarvu, muidu „?"); otsing 1600–1995, üksikud
# vale-aastad (lehenumber „1600") mediaani ei mõjuta — varaseim tegelik rühm 1829–1869 (kontroll 23.11)
AJASTUD = [(1870, "enne1870"), (1900, "1870-1899"), (1918, "1900-1917"), (1941, "1918-1940"), (9999, "1941+")]
NUMBER_RE = re.compile(r"[\d\s.,:/]{1,6}")


def veerise_klassid(page_xml, regs):
    """v6 veerisetuvastus (scripts/veeris_tuvastus.py, reeglid kasutaja kontrolliga 14.10) RA lehel.
    → (klass[regiooni id], ploki-sisesed numbrid {(id, rea nr)} → <m>, regioonid kahtlase ploki-sisese veerisega)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import veeris_tuvastus as vt
    A = vt.analyysi(page_xml)
    if A is None:
        return {}, set(), set()
    klass = {r["el"].get("id"): r["klass"] for r in A["regioonid"]}
    minu = {r["id"]: r for r in regs}
    sees_m, kahtlane = set(), set()
    for r in A["regioonid"]:
        idx = r.get("veeris_sees_idx") or []
        rid = r["el"].get("id")
        if not idx:
            continue
        m = minu.get(rid)
        if m is None or len(m["read"]) != len(r["ridade_bbox"]):
            kahtlane.add(rid); continue
        # v6: ploki sees ainult number → <m>. RA täiendus (23.11, EAA.4513.1.1 lk 20 — Transkribus pani veerise
        # põhiregiooni): rida, mis jääb TERVIKUNA rangelt mediaanveerust välja (joonitud raamatus märkuste veerg
        # kohe teksti kõrval, 22 px vahet — 2 % lävi jättis välja), on veeris → <m>. Taandrida algab veeru sees.
        # v6 tolerantsitsoon serva ümber (rida ulatub mediaanservani) → kahtlane → kärbe välja.
        x0s = sorted(min(x for x, _ in p) for _, p in m["read"]); x1s = sorted(max(x for x, _ in p) for _, p in m["read"])
        m0, m1 = x0s[len(x0s) // 2], x1s[len(x1s) // 2]; vahe = 0
        ws = sorted(max(x for x, _ in p) - min(x for x, _ in p) for _, p in m["read"]); mw = ws[len(ws) // 2]
        for i in idx:
            t, p = m["read"][i]
            lx0, lx1 = min(x for x, _ in p), max(x for x, _ in p)
            if re.fullmatch(r"[\s+xX×†✝.,\-]*[+xX×†✝][\s+xX×†✝.,\-]*", t):
                # allkirjaristid „+++" / „xxx" nime all või kõrval: põhiteksti osa, mitte veeris
                # (EAA.1081.1.1 lk 40, kasutaja 24.11) — jääb põhireaks oma kohale
                continue
            if not NUMBER_RE.fullmatch(t) and lx1 - lx0 >= 0.5 * mw and (lx0 > m1 + vahe or lx1 < m0 - vahe):
                # põhiveerust väljas, aga põhirea laiune: teine tekstiplokk samas regioonis (pealepandud kaart,
                # EAA.1267.1.131 lk 13, kasutaja 24.11), mitte veeris → kahtlane, kärbe välja
                kahtlane.add(rid)
            elif NUMBER_RE.fullmatch(t) or lx0 > m1 + vahe or lx1 < m0 - vahe:
                sees_m.add((rid, i))
            else:
                kahtlane.add(rid)
    return klass, sees_m, kahtlane


def y_kattuvus(a, b):
    return max(0, min(a[3], b[3]) - max(a[1], b[1]))


def x_kaugus(a, b):
    return abs((a[0] + a[2]) / 2 - (b[0] + b[2]) / 2)


def x_vahe(a, b):
    return max(0, a[0] - b[2], b[0] - a[2])


def veeru_kast(regs, c):
    return [min(regs[j]["kast"][0] for j in c), min(regs[j]["kast"][1] for j in c),
            max(regs[j]["kast"][2] for j in c), max(regs[j]["kast"][3] for j in c)]


ILN_NUMBER = re.compile(r"[\d\s.,:/§°o]{1,6}")


FW_RE = re.compile(r"[-–—\s]*(\d{1,4})[.,]?[-–—\s]*")
LOIGUNR = re.compile(r"(§\s*)?\d{1,4}[.,)]?")
LOIGUNR_ALGUS = re.compile(r"((?:§\s*)?\d{1,4}[.,)]?)\s+(\S.*)")


def interlineaarsed(reg, idx):
    """Regiooni põhiridade (idx) interlineaarsed lisandused → [(L, B, x_keskpunkt, (Bx0, Bx1))].
    = veeris_tuvastus.interlineaarsed (v6, 14.10) ridade polügoonide ja Baseline'iga: L on lühike rida
    (< 0,5 mediaanlaiusest), mille baasjoon on kahe järjestikuse pika rea A ja B vahel (B−A < 1,4 × reasamm)
    ja mis kattub x-is mõlemaga; lisandus kuulub alumisse ritta B. Samad välistused (number, < 2 tähte,
    nimekiri, numbriga read, tsentreeritud pealkiri, A või B < 3 sõna). Sõnakoordinaate RA PAGE-is ei ole."""
    L = []
    for i in idx:
        t, p = reg["read"][i]
        xs = [x for x, _ in p]
        L.append(dict(i=i, t=t, x0=min(xs), x1=max(xs), y=reg["alus"][i]))
    if len(L) < 4:
        return []
    mw = sorted(l["x1"] - l["x0"] for l in L)[len(L) // 2]
    pikad = sorted([l for l in L if l["x1"] - l["x0"] >= 0.6 * mw], key=lambda l: l["y"])
    sammud = sorted(b["y"] - a["y"] for a, b in zip(pikad, pikad[1:]) if b["y"] > a["y"])
    if len(pikad) < 3 or not sammud:
        return []
    samm = sammud[len(sammud) // 2]
    cx = lambda l: (l["x0"] + l["x1"]) / 2
    kattub_x = lambda p, l: min(p["x1"], l["x1"]) - max(p["x0"], l["x0"]) > 0.5 * (l["x1"] - l["x0"])
    out = []
    for l in L:
        if l["x1"] - l["x0"] >= 0.5 * mw:
            continue
        yle = [p for p in pikad if p["y"] < l["y"] - 0.15 * samm and kattub_x(p, l)]
        alla = [p for p in pikad if p["y"] > l["y"] + 0.15 * samm and kattub_x(p, l)]
        if yle and alla and alla[0]["y"] - yle[-1]["y"] < 1.4 * samm:
            a, b = yle[-1], alla[0]
        elif not yle and alla and alla[0]["y"] - l["y"] < 0.7 * samm and l["t"][:1].islower():
            # regiooni esimene rida: lisandus esimese pika rea kohal („mõne", EAA.3736.1.3 lk 7, kasutaja 24.11);
            # pealkiri/lehenumber on ~1 reasamm kõrgemal või jääb välistuste taha; väiketäht, sest kaane
            # päiseread („M.P.T. / Korj. raamat", EAA.1040.1.1 lk 1) sattusid muidu <add>-iks
            a, b = None, alla[0]
        else:
            continue
        tol = 0.05 * mw
        if (ILN_NUMBER.fullmatch(l["t"]) or len(re.findall(r"[^\W\d_]", l["t"])) < 2
                or len(b["t"].split()) < 3
                or (a is None and abs(cx(l) - cx(b)) < 2 * tol)
                or (a is not None and (
                    (abs(l["x0"] - a["x0"]) < tol and abs(l["x0"] - b["x0"]) < tol)
                    or all(re.match(r"\s*\d", x["t"]) for x in (a, l, b))
                    or (abs(cx(l) - cx(a)) < tol and abs(cx(a) - cx(b)) < 2 * tol)
                    or len(a["t"].split()) < 3))):
            continue
        out.append((l["i"], b["i"], cx(l), (b["x0"], b["x1"])))
    return out


def veerise_grupid(read_m, yk):
    """Veerise read → [(paigutuse_y, tekst)]. Read jagatakse x-intervallide järgi veergudeks (vasakult
    paremale) ja veerus järjestikused read (vahe < 1 rea kõrgus) plokiks; ploki read lähevad KOOS ploki
    esimese rea kohale. Muidu läheksid kõrvuti veerud segi: kuupäev „Küündlk / 19mal / 1879." ja protokolli
    number „1" andsid „Küündlk, 1, 19mal" (EAA.1040.1.1 lk 9, kasutaja 24.11). Ühe veeru ja üksikute
    märkuste puhul sama tulemus mis v6 rea kaupa paigutus."""
    kast = lambda p: (min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p))
    kk = [(kast(p), t, p) for t, p in read_m]
    # sama veerg = x-kattuvus > ½ kitsama rea laiusest (union-find). Pelk intervallide liitmine ei sobi:
    # numbriveeru „2" ulatub kuupäevarea alla (EAA.1040.1.1 lk 9: „Webrur" 2155–2381, „2" 2369–2446)
    ema = list(range(len(kk)))

    def juur(i):
        while ema[i] != i:
            ema[i] = ema[ema[i]]; i = ema[i]
        return i
    for i, (a_, _, _) in enumerate(kk):
        for j in range(i):
            b_ = kk[j][0]
            if min(a_[2], b_[2]) - max(a_[0], b_[0]) > 0.5 * min(a_[2] - a_[0], b_[2] - b_[0]):
                ema[juur(i)] = juur(j)
    rv = collections.defaultdict(list)
    for i, z in enumerate(kk):
        rv[juur(i)].append(z)
    veerud = sorted(rv.values(), key=lambda v: min(z[0][0] for z in v))
    out = []
    for v in veerud:
        v.sort(key=lambda z: z[0][1])
        h = sorted(z[0][3] - z[0][1] for z in v)[len(v) // 2]
        y0, eelm = None, None
        for k, t, p in v:
            if eelm is None or k[1] - eelm[3] > h:
                # põhireaga samal kõrgusel veeris läheb SELLE rea ette (v6: esimese allpool oleva rea ette →
                # „§ 24." sattus oma lõigu esimese rea järele, EAA.4676.1.1 lk 7)
                y0 = yk(p) - 0.3 * (k[3] - k[1])
            out.append((y0, t)); eelm = k
    return out


def pane_kokku(regs, g, mg, sees_m, kahtlane):
    """Kärpe read: põhiregioonid lugemisjärjekorras, veerise read <m>…</m>-ina peremehe sisse esimese
    allpool oleva põhirea ette (= build_kurrent_v6.py „lisa"; kõrvuti veerud plokkidena, vt veerise_grupid).
    Interlineaarne lisandus → <add> rea B sisse (ADR 0067, v6 reegel ja lisa_add).
    → (read, põhiread[(t, p)], <m>-ridu, <add>-e, välja-põhjus)."""
    if any(regs[j]["id"] in kahtlane for j in g):
        return [], [], 0, 0, "veeris ploki sees (kahtlane, v6 reegel)"
    yk = lambda p: (min(y for _, y in p) + max(y for _, y in p)) / 2
    sisu, pohiread, m_ridu, n_add = {}, [], 0, 0
    # Lehenumber (ADR 0070, kasutaja 24.11 — kogu v7-s <fw>): ainult numbrist koosnev rida, mille keskpunkt on
    # kõrgeima tekstirea alaservast kõrgemal → <fw>…</fw> esimeseks reaks, olgu ta PAGE-is
    # veeris või põhirida (EAA.5402.1.117 lk 9 „16" ja „6."). Aastaarv-pealkiri („1879") ei ole lehenumber.
    def fw_kand(t):
        m = FW_RE.fullmatch(t)
        return bool(m) and not (len(m.group(1)) == 4 and 1600 <= int(m.group(1)) <= 1999)
    koik = [(j, i) for j in list(g) + list(mg) for i in range(len(regs[j]["read"]))]
    tekstiread = [regs[j]["read"][i][1] for j, i in koik if j in g and (regs[j]["id"], i) not in sees_m
                  and not fw_kand(regs[j]["read"][i][0])]
    fw, fw_ara = [], set()
    if tekstiread:
        # kõrgeim tekstirida; lehenumber võib olla ka TEMAGA samal kõrgusel (nurgas, EAA.3108.1.51 lk 17 „19"),
        # aga kui kärbes on hiljem N+1, on see protokolli-/lõigunumber (EAA.2944.1.1 lk 5 „6.", siis „7.")
        esim = min(tekstiread, key=lambda p: min(y for _, y in p))
        piir = max(y for _, y in esim)
        nrd = [int(FW_RE.fullmatch(regs[j]["read"][i][0]).group(1)) for j, i in koik if fw_kand(regs[j]["read"][i][0])]
        for j, i in koik:
            t, p = regs[j]["read"][i]
            if fw_kand(t) and yk(p) < piir and int(FW_RE.fullmatch(t).group(1)) + 1 not in nrd:
                fw.append((yk(p), min(x for x, _ in p), t)); fw_ara.add((j, i))
    lisa_m = collections.defaultdict(list)   # reaalgusest eraldatud veerisenumbrid → [(tekst, polügoon)]
    for j in g:
        rr = regs[j]["read"]
        idx = [i for i in range(len(rr)) if (regs[j]["id"], i) not in sees_m and (j, i) not in fw_ara]
        tekst = {i: rr[i][0] for i in idx}
        # Lõigunumbrid veerisveerus: osa on PAGE-is eraldi rida (→ <m>), osa põhireaga ühes TextLine'is
        # („§ 20 Maakonna-nõukogu…", EAA.4676.1.1 lk 7, kasutaja 24.11: kõik on marginaalid). Kui regioonis
        # on eraldi veerisenumbreid, tõstetakse sama veeru kõrguselt algav reaalguse number samuti <m>-iks.
        nm = [rr[i][1] for i in range(len(rr)) if (regs[j]["id"], i) in sees_m and LOIGUNR.fullmatch(rr[i][0])]
        if nm:
            mx1 = max(max(x for x, _ in p) for p in nm)
            for i in idx:
                m = LOIGUNR_ALGUS.match(tekst[i])
                if m and min(x for x, _ in rr[i][1]) < mx1:
                    lisa_m[j].append((m.group(1), rr[i][1])); tekst[i] = m.group(2)
        kand = interlineaarsed(regs[j], idx)
        ahel = {li for li, *_ in kand}
        lisad, valja = collections.defaultdict(list), set()
        for li, bi, x, bx in kand:
            if bi not in ahel:                       # B on ise lisandus (ahel) — ei puutu
                lisad[bi].append((tekst[li], x, bx, None)); valja.add(li)
        for bi, ls in lisad.items():
            tekst[bi] = lisa_add(tekst[bi], ls); n_add += len(ls)
        sisu[j] = [(yk(rr[i][1]), tekst[i]) for i in idx if i not in valja]
        pohiread += [rr[i] for i in idx]

    def lisa(host, y, t):
        rr = sisu[host]
        k = next((q for q, (yy, _) in enumerate(rr) if yy > y), len(rr))
        rr.insert(k, (y, f"<m>{t}</m>"))
    for j in g:
        rm = [regs[j]["read"][i] for i in range(len(regs[j]["read"]))
              if (regs[j]["id"], i) in sees_m and (j, i) not in fw_ara] + lisa_m[j]
        for y, t in veerise_grupid(rm, yk):
            lisa(j, y, t); m_ridu += 1
    if mg:
        vread = [t for j in mg for t, _ in regs[j]["read"]]
        num = sum(1 for t in vread if NUMBER_RE.fullmatch(t))
        if len(vread) >= 15 and num > 0.4 * len(vread):
            return [], [], 0, 0, "veeris: numbritabel (v6 reegel)"
        if sum(map(len, vread)) > 0.5 * sum(len(t) for t, _ in pohiread):
            return [], [], 0, 0, "veeris: rööptekst > ½ põhitekstist (v6 reegel)"
    host_read = collections.defaultdict(list)
    for m in mg:
        host = max(g, key=lambda j: (y_kattuvus(regs[m]["kast"], regs[j]["kast"]), -x_kaugus(regs[m]["kast"], regs[j]["kast"])))
        host_read[host] += [x for i, x in enumerate(regs[m]["read"]) if (m, i) not in fw_ara]
    for host, rm in host_read.items():
        for y, t in veerise_grupid(rm, yk):
            lisa(host, y, t); m_ridu += 1
    return ([f"<fw>{t}</fw>" for _, _, t in sorted(fw)] + [t for j in g for _, t in sisu[j]],
            pohiread, m_ridu, n_add, "")


def suurim_tyhik(read):
    """Suurim tühi vertikaalne vahe põhiridade vahel rea mediaankõrgustes (kattuvad read liidetakse).
    Keset kärbet transkribeerimata (TextLine'ita) read jätavad GT ridade vahele tühiku (EAA.923.1.7918 lk 5
    „Man ollid: / Pääkohtomees…", kasutaja 24.11) — koos mudeli lisaridadega → ra_et_puudu.py nimekiri."""
    if len(read) < 2:
        return 0.0
    k = sorted((min(y for _, y in p), max(y for _, y in p)) for _, p in read)
    h = sorted(b - a for a, b in k)[len(k) // 2] or 1
    tyh, alla = 0.0, k[0][1]
    for a, b in k[1:]:
        tyh = max(tyh, (a - alla) / h); alla = max(alla, b)
    return tyh


def veerud(regs, g, min_tyhik):
    """Jagab rühma regioonid x-telje tühikute kohalt veergudeks (regioonid jäävad terveks).
    Tagastab veerud vasakult paremale, igaüks regioonide indeksid lugemisjärjekorras."""
    iv = sorted((regs[j]["kast"][0], regs[j]["kast"][2], j) for j in g)
    veerg, out, lopp = [], [], None
    for x0, x1, j in iv:
        if lopp is not None and x0 - lopp >= min_tyhik:
            out.append(veerg); veerg = []
        veerg.append(j); lopp = x1 if lopp is None else max(lopp, x1)
    out.append(veerg)
    jrk = {j: i for i, j in enumerate(g)}
    return [sorted(v, key=jrk.get) for v in out]


def tabeli_osa(read):
    """Tabeli tunnus: ridade osa, millel on samal kõrgusel (y-kattuvus ≥ 50 % madalamast) horisontaalselt
    eraldi kõrvalrida. Proosas ainult veerisemärkused; tabelis peaaegu iga rida."""
    kastid = []
    for _, p in read:
        xs = [x for x, _ in p]; ys = [y for _, y in p]
        kastid.append((min(xs), min(ys), max(xs), max(ys)))
    n = 0
    for i, a in enumerate(kastid):
        for j, b in enumerate(kastid):
            if i == j:
                continue
            yk = min(a[3], b[3]) - max(a[1], b[1])
            if yk >= 0.5 * min(a[3] - a[1], b[3] - b[1]) and (a[2] < b[0] or b[2] < a[0]):
                n += 1; break
    return n / len(kastid) if kastid else 0.0


def kattub(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def ryhmita(regs, vahe):
    """Union-find üle laiendatud kastide; tagastab rühmad regioonide indeksitena (lugemisjärjekord säilib)."""
    n = len(regs); ema = list(range(n))

    def juur(i):
        while ema[i] != i:
            ema[i] = ema[ema[i]]; i = ema[i]
        return i
    lai = [[k[0] - vahe, k[1] - vahe, k[2] + vahe, k[3] + vahe] for k in (r["kast"] for r in regs)]
    muutus = True
    while muutus:  # liidetud rühma kast võib uue naabri kinni püüda
        muutus = False
        kastid = {}
        for i in range(n):
            j = juur(i); k = kastid.setdefault(j, list(lai[i]))
            kastid[j] = [min(k[0], lai[i][0]), min(k[1], lai[i][1]), max(k[2], lai[i][2]), max(k[3], lai[i][3])]
        juured = list(kastid)
        for a in range(len(juured)):
            for b in range(a + 1, len(juured)):
                ja, jb = juur(juured[a]), juur(juured[b])
                if ja != jb and kattub(kastid[juured[a]], kastid[juured[b]]):
                    ema[jb] = ja; muutus = True
    g = collections.OrderedDict()
    for i in range(n):
        g.setdefault(juur(i), []).append(i)
    return list(g.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parquet"); ap.add_argument("--valja", required=True)
    ap.add_argument("--allikas", default="ra_et")
    ap.add_argument("--fondid", default="EAA,ERA", help="AIS-viite eesliide; ERA ei hõlma ERA.R-i, EAA ei hõlma EAA.P-d (nõukogude aeg)")
    ap.add_argument("--test-dok", type=int, default=0, help="juhuslik dokumentide arv (0 = kõik)")
    ap.add_argument("--ais", help="ainult need AIS-viited (komaga), proovideks")
    ap.add_argument("--lehti", type=int, default=0, help="lehti dokumendist (0 = kõik)")
    ap.add_argument("--holdout-dok", type=int, default=0, help="terved dokumendid, ajastute kaupa ringiratast")
    ap.add_argument("--lehti-ajastu", help='lehti dokumendist ajastu järgi, nt "enne1870:30,1870-1899:20,1900-1917:10,1918-1940:5,1941+:3,?:5"')
    ap.add_argument("--vahe", type=float, default=0.01); ap.add_argument("--varu", type=float, default=0.012)
    ap.add_argument("--min-ridu", type=int, default=5); ap.add_argument("--masinkiri-cv", type=float, default=0.03)
    ap.add_argument("--veeru-tyhik", type=float, default=0.003, help="x-tühik regioonide vahel, mis jagab veergudeks")
    ap.add_argument("--min-laius", type=float, default=0.12, help="kitsam veerg (osa pikemast küljest) välja")
    ap.add_argument("--tabel", type=float, default=0.30, help="kõrvuti ridade osa, millest alates tabel/veeris → välja")
    ap.add_argument("--jata", help="ra_et_kontroll.py jata.tsv: need kärped välja (osaline GT)")
    ap.add_argument("--max-kylg", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=3407)
    a = ap.parse_args()

    fondid = a.fondid.split(",")
    def fond_ok(ais):
        f = re.match(r"[A-Za-z]+(\.[RP])?", ais or "")
        return bool(f) and f.group(0) in fondid

    pf = pq.ParquetFile(a.parquet)
    meta = []  # (rg, i, dok, ais, lk)
    aastad = collections.defaultdict(list)   # dokumendi aastaarvud GT tekstist (metaandmetes aastat pole)
    for rg in range(pf.num_row_groups):
        d = pf.read_row_group(rg, columns=["document_title", "AIS_reference", "page_number", "page"]).to_pydict()
        for i in range(len(d["AIS_reference"])):
            if fond_ok(d["AIS_reference"][i]):
                meta.append((rg, i, d["document_title"][i], d["AIS_reference"][i], d["page_number"][i]))
                tekst = " ".join(re.findall(r"<Unicode>([^<]*)</Unicode>", d["page"][i]))
                aastad[d["document_title"][i]] += [int(y) for y in re.findall(r"(?<!\d)(1[6-9]\d\d)(?!\d)", tekst)
                                                   if 1600 <= int(y) <= 1995]
    def ajastu(dk):
        y = aastad[dk]
        if len(y) < 3:
            return "?"
        m = sorted(y)[len(y) // 2]
        return next(n for piir, n in AJASTUD if m < piir)
    rnd = random.Random(a.seed)
    dokid = sorted({m[2] for m in meta})
    if a.test_dok:
        dokid = sorted(rnd.sample(dokid, min(a.test_dok, len(dokid))))
    if a.ais:   # proov kindlate toimikutega (kõik lehed); juhuvalik lõpuehitusega ei kattu
        ais = set(a.ais.split(","))
        meta = [m for m in meta if m[3] in ais]
        dokid = sorted({m[2] for m in meta})
    kvoot = dict(x.split(":") for x in a.lehti_ajastu.split(",")) if a.lehti_ajastu else {}
    valik = []
    for dk in dokid:
        lk = [m for m in meta if m[2] == dk]
        n = int(kvoot.get(ajastu(dk), a.lehti)) if kvoot else a.lehti
        valik += sorted(rnd.sample(lk, min(n, len(lk)))) if n else lk
    # holdout: terved dokumendid, ajastute kaupa ringiratast (varasemad ees; > 1940 ja teadmata mitte)
    holdout_dok = set()
    if a.holdout_dok:
        ryhm = collections.defaultdict(list)
        for dk in dokid:
            ryhm[ajastu(dk)].append(dk)
        jrk = [n for _, n in AJASTUD if n != "1941+"]
        for x in jrk:
            rnd.shuffle(ryhm[x])
        while len(holdout_dok) < a.holdout_dok and any(ryhm[x] for x in jrk):
            for x in jrk:
                if ryhm[x] and len(holdout_dok) < a.holdout_dok:
                    holdout_dok.add(ryhm[x].pop())
    Path(a.valja).mkdir(parents=True, exist_ok=True)
    with open(Path(a.valja) / "dokumendid.tsv", "w", encoding="utf-8") as f:
        f.write("dokument\tajastu\taastaid\tlehti_kokku\tvalitud\tholdout\n")
        for dk in dokid:
            f.write(f"{dk}\t{ajastu(dk)}\t{len(aastad[dk])}\t{sum(1 for m in meta if m[2] == dk)}\t"
                    f"{sum(1 for m in valik if m[2] == dk)}\t{'jah' if dk in holdout_dok else ''}\n")
    print("ajastud: " + ", ".join(f"{n} {sum(1 for dk in dokid if ajastu(dk) == n)} dok / "
                                  f"{sum(1 for m in valik if ajastu(m[2]) == n)} lk" for n in [x for _, x in AJASTUD] + ["?"]), file=sys.stderr)
    print(f"fondid {fondid}: dokumente {len(dokid)}, lehti {len(valik)}, holdout-dok {sorted(holdout_dok)}", file=sys.stderr)

    jata = {}
    if a.jata:
        for x in csv.DictReader(open(a.jata, encoding="utf-8"), delimiter="\t"):
            jata[x["kärbe"]] = x["põhjus"]
    v = Path(a.valja); (v / "images").mkdir(parents=True, exist_ok=True); (v / "ulevaade").mkdir(exist_ok=True)
    read_out, tsv, kaardid = [], [], []
    vajab = collections.defaultdict(list)
    for m in valik:
        vajab[m[0]].append(m)
    for rg in sorted(vajab):
        d = pf.read_row_group(rg, columns=["image", "page"]).to_pydict()
        for (_, i, dok, ais, lk) in vajab[rg]:
            olek, W, H, regs = loe_page(d["page"][i])
            tyvi = re.sub(r"[^\w.-]", "_", f"{a.allikas}_{ais}_{lk}")
            if olek not in {"GT", "FINAL", "DONE"} or not regs:
                tsv.append([tyvi, dok, ais, lk, "-", "", 0, f"vahele: olek {olek}, regioone {len(regs)}"]); continue
            b = d["image"][i]; b = b["bytes"] if isinstance(b, dict) else b
            im = Image.open(io.BytesIO(b))
            # EXIF-pööre muudaks koordinaatide raami — Transkribuse koordinaadid on salvestatud piksliraamis
            if im.getexif().get(0x0112, 1) not in (1, None):
                tsv.append([tyvi, dok, ais, lk, "-", "", 0, "HOIATUS: EXIF orientation ≠ 1, kärbe toorraamis"])
            im = im.convert("RGB")
            sx, sy = im.width / W, im.height / H
            for r in regs:
                r["kast"] = [r["kast"][0] * sx, r["kast"][1] * sy, r["kast"][2] * sx, r["kast"][3] * sy]
            L = max(im.size)
            ryhmad = ryhmita(regs, a.vahe * L)
            yl = im.copy(); yl.thumbnail((1400, 1400)); k = yl.width / im.width
            dr = ImageDraw.Draw(yl)
            for r in regs:
                for _, p in r["read"]:
                    dr.line([(x * sx * k, y * sy * k) for x, y in p] + [(p[0][0] * sx * k, p[0][1] * sy * k)], fill=(40, 90, 255), width=1)
            karbid = []
            # Veeris (v6 tuvastus, scripts/veeris_tuvastus.py): klass regiooni id järgi + ploki-sisesed kandidaadid
            klass, sees_m, sees_kahtlane = veerise_klassid(d["page"][i], regs)
            for j, r in enumerate(regs):
                if klass.get(r["id"], "").startswith("veeris"):
                    for _, p in r["read"]:
                        dr.line([(x * sx * k, y * sy * k) for x, y in p] + [(p[0][0] * sx * k, p[0][1] * sy * k)], fill=(255, 140, 0), width=2)
            # rühm → veerud PÕHITEKSTI järgi (leheküljed); veeris jääb peremehe veergu; ≥ 3 veergu = tabel
            osad = []
            for g in ryhmad:
                pohi = [j for j in g if not klass.get(regs[j]["id"], "").startswith(("veeris", "naaberleht"))]
                if not pohi:
                    continue
                # „Veeris", mille read on vähemalt poole põhirea laiused, on eraldi tekstiplokk (pealepandud kaart
                # „Sellega teatan Teile…" kirja kõrval, EAA.1267.1.131 lk 13, kasutaja 24.11: 10 rida <m>-iks ja
                # kärbe üle kahe lehe) → põhiregiooniks, veerujaotus annab talle oma kärpe. Päris veeris on kitsas.
                laius = lambda j: sorted(max(x for x, _ in p) - min(x for x, _ in p) for _, p in regs[j]["read"])
                pl = sorted(w for j in pohi for w in laius(j))
                mw = pl[len(pl) // 2]
                for j in g:
                    if klass.get(regs[j]["id"], "").startswith("veeris") and len(regs[j]["read"]) >= 2:
                        lw = laius(j)
                        if lw[len(lw) // 2] >= 0.5 * mw:
                            klass[regs[j]["id"]] = "põhi (lai veeris)"
                pohi = [j for j in g if not klass.get(regs[j]["id"], "").startswith(("veeris", "naaberleht"))]
                vv = veerud(regs, pohi, a.veeru_tyhik * L)
                if len(vv) >= 3:
                    osad.append((g, [], f"tabel ({len(vv)} veergu)")); continue
                vm = {id(c): [] for c in vv}
                for j in g:
                    if klass.get(regs[j]["id"], "").startswith("veeris"):
                        # lähim veerg SERVAST servani (y-kattuvus peab olema); y-kattuvus esimese võtmena
                        # andis avatud raamatus vasaku lehe veerise paremale lehele (EAA.2944.1.1 lk 9)
                        c = max(vv, key=lambda c: (y_kattuvus(regs[j]["kast"], veeru_kast(regs, c)) > 0,
                                                   -x_vahe(regs[j]["kast"], veeru_kast(regs, c))))
                        vm[id(c)].append(j)
                osad += [(c, vm[id(c)], "") for c in vv]
            for n, (g, mg, eel) in enumerate(osad):
                read, pohiread, m_ridu, n_add, m_kahtlus = pane_kokku(regs, g, mg, sees_m, sees_kahtlane)
                if not eel and m_kahtlus:
                    eel = m_kahtlus
                g = list(g) + list(mg)   # kärpekast hõlmab ka veerise
                kast = [min(regs[j]["kast"][0] for j in g), min(regs[j]["kast"][1] for j in g),
                        max(regs[j]["kast"][2] for j in g), max(regs[j]["kast"][3] for j in g)]
                vr = a.varu * L
                kast = [max(0, kast[0] - vr), max(0, kast[1] - vr), min(im.width, kast[2] + vr), min(im.height, kast[3] + vr)]
                kast = [int(round(x)) for x in kast]
                nimi = f"{tyvi}_{n}.jpg"
                cvs = [c for c in [laius_cv(regs[j]["read"]) for j in g] + [laius_cv([x for j in g for x in regs[j]["read"]])]
                       if c is not None]
                laius = (max(regs[j]["kast"][2] for j in g) - min(regs[j]["kast"][0] for j in g)) / L
                t_osa = tabeli_osa(pohiread)   # veerise read ei loe — need ongi kõrval
                if eel:
                    pohjus = eel
                elif nimi in jata or tyvi in jata:   # lehe tüvi ilma _n-ta = kogu leht (käsitsi, numeratsioon võib nihkuda)
                    pohjus = f"kontroll: {jata.get(nimi) or jata[tyvi]}"
                elif len(read) < a.min_ridu:
                    pohjus = f"ridu < {a.min_ridu}"
                elif laius < a.min_laius:
                    pohjus = f"kitsas veerg ({laius:.2f}, veeris/numbrid?)"
                elif cvs and min(cvs) < a.masinkiri_cv:
                    pohjus = f"masinkiri (laius/täht CV {min(cvs):.3f})"
                elif t_osa >= a.tabel:
                    pohjus = f"kõrvuti read {t_osa:.2f} (tabel/veeris)"
                else:
                    pohjus = ""
                if pohjus:
                    dr.rectangle([x * k for x in kast], outline=(230, 30, 30), width=3)
                    dr.text((kast[0] * k + 4, kast[1] * k + 2), pohjus, fill=(230, 30, 30))
                    tsv.append([nimi, dok, ais, lk, n, ",".join(map(str, kast)), len(read), f"vahele: {pohjus}"]); continue
                dr.rectangle([x * k for x in kast], outline=(20, 180, 60), width=3)
                dr.text((kast[0] * k + 4, kast[1] * k + 2), str(n), fill=(20, 180, 60))
                c = im.crop(kast)
                if max(c.size) > a.max_kylg:
                    c.thumbnail((a.max_kylg, a.max_kylg))
                c.save(v / "images" / nimi, quality=92)
                read_out.append([f"images/{nimi}", "\n".join(read), a.allikas, dok])
                tsv.append([nimi, dok, ais, lk, n, ",".join(map(str, kast)), len(read), " ".join(x for x in (f"<m> {m_ridu}" if m_ridu else "", f"<add> {n_add}" if n_add else "",
                                                   f"tühik {suurim_tyhik(pohiread):.1f}") if x)])
                karbid.append((nimi, read))
            yl.save(v / "ulevaade" / f"{tyvi}.jpg", quality=80)
            kaardid.append((tyvi, dok, ais, lk, len(regs), karbid))

    with open(v / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"]); w.writerows(r[:3] for r in read_out)
    ho = sorted(r[0].split("/")[1] for r in read_out if r[3] in holdout_dok)
    (v / "holdout.txt").write_text(f"# {a.allikas} holdout (ra_et_gt.py): terved dokumendid {sorted(holdout_dok)}\n" + "".join(x + "\n" for x in ho))
    with open(v / "karped.tsv", "w", encoding="utf-8") as f:
        f.write("kärbe\tdokument\tais\tlk\trühm\tkast\tridu\tmärkus\n")
        for r in tsv:
            f.write("\t".join(map(str, r)) + "\n")

    e = html.escape
    with open(v / "ulevaade" / "index.html", "w", encoding="utf-8") as f:
        f.write("<!doctype html><meta charset=utf-8><title>ra_et kärped</title><style>body{font:14px sans-serif;margin:1em}"
                ".kaader{border-top:2px solid #999;padding:1em 0}.yl{max-width:100%}.k{display:flex;gap:1em;margin:.8em 0}"
                ".k img{max-width:55vw;max-height:90vh;border:1px solid #ccc}.k pre{white-space:pre-wrap;font:13px monospace;flex:1}"
                "</style><h1>ra_et kärped</h1><p>roheline = kärbe (number = rühm), sinine = GT rida, punane = vahele jäetud rühm (vähe ridu)</p>")
        for tyvi, dok, ais, lk, nreg, karbid in kaardid:
            f.write(f"<div class=kaader id='{e(tyvi)}'><h3>{e(dok)} — {e(ais)} lk {e(str(lk))} · regioone {nreg}, kärpeid {len(karbid)}</h3>"
                    f"<img class=yl src='{e(tyvi)}.jpg'>")
            for nimi, read in karbid:
                f.write(f"<div class=k><img loading=lazy src='../images/{e(nimi)}'><pre><b>{e(nimi)}</b>\n{e(chr(10).join(read))}</pre></div>")
            f.write("</div>")
    print(f"kärpeid {len(read_out)} ({len(kaardid)} kaadrist), ridu {sum(r[1].count(chr(10)) + 1 for r in read_out)}, "
          f"holdout {len(ho)}; vahele {sum(1 for r in tsv if r[7].startswith('vahele'))} → {v / 'ulevaade/index.html'}", file=sys.stderr)


if __name__ == "__main__":
    main()
