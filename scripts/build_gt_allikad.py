#!/usr/bin/env python3
"""Välised PAGE/ALTO GT-allikad → kurrendi allikakaust (v8, 07.12.2026; SEIS §3.4n etapp 2c).

Üks ehitaja, allikad tabelis ALLIKAD. Iga allikas → data/<nimi>/{metadata.csv, holdout.txt, images/, SOURCE.txt}
(nagu build_kurrent_v7 ootab). Allikapõhine teisendus elab kurrent_kuju.py-s; ühine yhtlusta + fw_kuju
rakenduvad build_kurrent_v8-s kõigile allikatele.

Rea paigutus (geomeetriast, PAGE Coords / ALTO VPOS-HPOS):
  * põhitekst lugemisjärjekorras (PAGE ReadingOrder, siis RO-välised regioonid; ALTO dokumendi järjekord);
  * veeris (PAGE type=marginalia, ALTO MarginTextZone) → iga rida eraldi <m>…</m> esimese samal kõrgusel või
    allpool oleva põhirea ette (gt-stiil.md „Veeris");
  * lehenumber (PAGE type=page-number / struct Seitenzahl, ALTO NumberingZone) → <fw>…</fw> esimeseks reaks;
  * VALJA_LIIGID (templid, illustratsioon, digiteerimisartefakt, toimetaja kommentaar …) → välja.
Allikapõhine: rea lõpu ⸗ / = / - tähe järel → ¬; lühendusmärk makroniks (lyhend_makron, U+0303/U+0305 → U+0304);
Bozen u-kaar → u; editsiooniallikatel toimetaja_valja (None → leht välja); 〚〛 lehed välja (mkn).
Pildid: kohalik (hardlink, sama ketas) või allalaadimine (vahemälu /data/datasets/raw_img/<allikas>/, 1 s paus).

  venv/bin/python scripts/build_gt_allikad.py --allikas read_bozen --kuiv     # statistika + 3 näidet, ei kirjuta
  venv/bin/python scripts/build_gt_allikad.py --allikas read_bozen            # → data/read_bozen
  venv/bin/python scripts/build_gt_allikad.py --nimekiri                       # allikad ja olek
"""
import csv, glob, os, random, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kurrent_kuju import toimetaja_valja, u_kaar   # noqa: E402
from lyhend_makron import makroniks                 # noqa: E402

RAW = Path("/data/datasets/raw_xml")
IMG_CACHE = Path("/data/datasets/raw_img")
SEED = 3407
VEERIS = {"marginalia", "margintextzone"}
NUMBER = {"page-number", "seitenzahl", "numberingzone"}
VALJA_LIIGID = {"commentary", "illustration", "stempel", "poststempel", "briefmarke", "graphiczone", "musiczone",
                "digitizationartefactzone", "damagezone", "monogramm"}


def _mkn_url(xml):
    d = Path(xml).parent.parent; nr = Path(xml).stem
    mets = (d / "mets.xml").read_text(encoding="utf-8")
    return next(u for u in re.findall(r'xlink:href="(https://digital\.slub[^"]*)"', mets) if f"/{nr}.tif.original.jpg" in u)


def _sbb_url(xml):
    ppn = next(p for p in Path(xml).parts if re.fullmatch(r"\d{8,10}X?", p))
    return f"https://content.staatsbibliothek-berlin.de/dc/PPN{ppn}-{Path(xml).stem}/full/full/0/default.jpg"


def _kohalik(*kaustad):
    """Pilt XML-i tüve järgi antud suhtelistes kaustades (XML-i kausta suhtes)."""
    def f(xml):
        x = Path(xml)
        for k in kaustad:
            for e in (".jpg", ".JPG", ".jpeg", ".png", ".tif"):
                p = (x.parent / k / (x.stem + e)).resolve()
                if p.exists():
                    return p
        return None
    return f


def _dok_bozen(xml):
    return Path(xml).parts[-3]                       # Training / Validation


ALLIKAD = {
    "read_bozen": dict(
        glob="read_bozen/Train-And-Val-ICFHR-2016/PublicData/*/page/*.xml", pilt=_kohalik("../Images"),
        dok=_dok_bozen, holdout=("Validation", 10), u_kaar=True, geom_veeris=True,
        markus="READ Bozen raeprotokollid 1470–1805, CC BY 4.0 (zenodo 218236); 1. prioriteet (kasutaja 24.11)"),
    "mkn_herrnhut": dict(
        glob="mkn-kurrent-gt/data/*/GT-PAGE/*.xml", url=_mkn_url, dok=lambda x: Path(x).parts[-3],
        # mkn_test-i (data/mkn_test, 20 lk) dokumendid = holdout-dokumendid; holdouti lähevad AINULT need 20 lehte,
        # ülejäänud nende dokumentide lehed välja (mitte treeningusse) — SEIS §3.4m p 0b
        holdout_lehed="data/mkn_test/holdout.txt", valja_dok={"GN_1771_4_GN_A_158", "GN_1806_4_GN_A_354"},
        jata_sulud=True, fw_ylal=True, jarjenr_kontroll="scripts/andmed/mkn_mudeli_lehenumbrid.tsv",
        nimi=lambda x: f"{Path(x).parts[-3]}_{Path(x).stem}.jpg",   # fw_ylal: lk nr jooksva pealkirja kõrval (kasutaja 07.12)
        markus="Herrnhuti Gemein-Nachrichten 1765–1807, Public Domain (github bertsky/mkn-kurrent-gt)"),
    "fondue_de18": dict(
        glob="FONDUE-DE-MSS-18/data/*/*.xml", pilt=_kohalik("."), dok=lambda x: Path(x).parts[-2], holdout=(None, 5), esinumber_valja=True, litt_veeris=True,
        markus="FoNDUE-DE-MSS-18, 18. saj saksa käsikirjad (HTR-United)"),
    "sbb_frauen": dict(
        glob="frauen_fokus/ms_PAGE/*/[0-9]*.xml", url=_sbb_url, dok=lambda x: Path(x).parts[-2], holdout=(None, 10),
        toimetaja=True, fw_ylal=True, nimi=lambda x: f"frauen_{Path(x).parts[-2]}_{Path(x).stem}.jpg",   # fw_ylal: lk nr ka arhiivimärke („acc. Darmst.“) järel (kasutaja 07.12)
        markus="Frauen* im Fokus (SBB), CC0, zenodo 11038498"),
    "sbb_fanny": dict(
        glob="fanny_wilhelm/*/[Pp][Aa][Gg][Ee]/[0-9]*.xml", url=_sbb_url, dok=lambda x: Path(x).parts[-3],
        holdout=(None, 10), toimetaja=True, poore_valja=True, fw_ylal="koik",   # kirja nr üleval/all/küljel (kasutaja 07.12)
        nimi=lambda x: f"fanny_{Path(x).parts[-3]}_{Path(x).stem}.jpg",
        markus="Fanny Mendelssohn → Wilhelm Hensel kirjad (SBB), CC BY 4.0, zenodo 15223355"),
}


def _ln(e):
    return e.tag.rsplit("}", 1)[-1]


def _kids(e, nimi):
    return [c for c in e.iter() if _ln(c) == nimi]


def _liik(*sildid):
    for s in sildid:
        s = (s or "").strip().lower()
        if s in VEERIS:
            return "m"
        if s in NUMBER:
            return "fw"
        if s in VALJA_LIIGID:
            return None
    return "t"


def _struct(e):
    m = re.search(r"structure \{type:([^;}]+)", e.get("custom") or "")
    return m.group(1) if m else None


def _xy(points):
    p = [tuple(int(float(v)) for v in q.split(",")) for q in (points or "").split() if "," in q]
    if not p:
        return 0, 0, 0
    ys = [q[1] for q in p]
    return min(ys), min(q[0] for q in p), max(ys) - min(ys)


def loe_page(s, geom_veeris=False, fw_ylal=False):
    """→ [(liik, y, x, h, tekst)] lugemisjärjekorras. geom_veeris: regioonitüübita allikas (Bozen) → veeris geomeetriast."""
    r = ET.fromstring(s.encode("utf-8"))
    regs = {g.get("id"): g for g in _kids(r, "TextRegion")}
    ro = [x.get("regionRef") for x in _kids(r, "RegionRefIndexed")]
    jrk = [x for x in ro if x in regs] + [x for x in regs if x not in ro]
    geo = _veeris_geomeetriast(regs, r) if geom_veeris else {}
    pg = [e for e in r.iter() if _ln(e) == "Page"]
    kõrgus = int(pg[0].get("imageHeight") or 0) if pg else 0
    out = []
    for rid in jrk:
        g = regs[rid]
        for tl in [c for c in g if _ln(c) == "TextLine"]:
            liik = _liik(_struct(tl) if _struct(tl) not in (None, "default", "text") else None, g.get("type"), _struct(g))
            te = [c for c in tl if _ln(c) == "TextEquiv"]
            u = [c for c in (te[-1] if te else []) if _ln(c) == "Unicode"]
            t = re.sub(r"\s+", " ", _kriipsuta_valja((u[0].text or "") if u else "", tl.get("custom"))).strip()
            if liik == "t" and rid in geo:
                liik = geo[rid]
            if (geom_veeris or fw_ylal) and re.fullmatch(r"[<\[]?\d{1,4}\.?[>\]]?", t.strip()):
                # Bozen: lehenumber = üksik numbririda lehe ülemises 15 %-s, regioonist sõltumata (veeriseveerus,
                # hilisemas lugemisjärjekorras; „<16>“ — kasutaja leid 07.12, lk 393)
                co = [c for c in tl if _ln(c) == "Coords"]
                if fw_ylal == "koik" or _xy(co[0].get("points") if co else "")[0] < 0.15 * kõrgus:
                    liik, t = "fw", t.strip().strip("<>[]")
            if not t or liik is None:
                continue
            co = [c for c in tl if _ln(c) == "Coords"]
            y, x, h = _xy(co[0].get("points") if co else "")
            out.append((liik, y, x, h, t))
    return out


_KRIIPS = re.compile(r"textStyle \{offset:(\d+); *length:(\d+);[^}]*strikethrough:true")


def _kriipsuta_valja(tekst, custom):
    """Transkribuse läbikriipsutus (TextLine custom `textStyle {offset; length; strikethrough:true}`) → tekst välja,
    nagu kurrendi GT-stiilis (Bozen 135 kohta / 100 lk; kasutaja leid lk 72, 07.12). Nihked on toores Unicode'is."""
    for o, n in sorted(((int(a), int(b)) for a, b in _KRIIPS.findall(custom or "")), reverse=True):
        tekst = tekst[:o] + tekst[o + n:]
    return tekst


def _reg_kast(g):
    co = [c for c in g if _ln(c) == "Coords"]
    p = [tuple(int(float(v)) for v in q.split(",")) for q in (co[0].get("points") if co else "").split() if "," in q]
    if not p:
        return None
    xs, ys = [q[0] for q in p], [q[1] for q in p]
    return min(xs), max(xs), min(ys), max(ys)


def _veeris_geomeetriast(regs, root):
    """{regiooni id: "m" | "fw"} — Bozenil regioonitüüpe pole (07.12, kasutaja: veeris peab olema <m>).
    Põhiveerg = enim ridu sisaldav regioon (+ need, mis temaga x-is enamuses kattuvad). Regioon, mille keskpunkt
    jääb põhiveerust vasakule või paremale → veeris. Üks lühike numbririda põhiteksti kohal → lehenumber (fw)."""
    kast, read = {}, {}
    for rid, g in regs.items():
        k = _reg_kast(g)
        tl = [c for c in g if _ln(c) == "TextLine"]
        if k and tl:
            kast[rid], read[rid] = k, tl
    if len(kast) < 2:
        return {}
    suur = max(kast, key=lambda r: len(read[r]))
    x0, x1 = kast[suur][0], kast[suur][1]
    pohi = [r for r in kast if min(kast[r][1], x1) - max(kast[r][0], x0) > 0.5 * (kast[r][1] - kast[r][0])]
    x0 = min(kast[r][0] for r in pohi); x1 = max(kast[r][1] for r in pohi)
    y0 = min(kast[r][2] for r in pohi)
    out = {}
    for r, (a, b, c, d) in kast.items():
        if r in pohi:
            continue
        tekst = " ".join("".join(u.text or "" for u in c2.iter() if _ln(u) == "Unicode") for c2 in read[r]).strip()
        if len(read[r]) == 1 and re.fullmatch(r"\d{1,4}\.?", tekst) and d <= y0 + 50:
            out[r] = "fw"
        elif (a + b) / 2 < x0 or (a + b) / 2 > x1:
            out[r] = "m"
    return out


_LITT = r"[Ll]itt\.? ?[A-Z]\.?"


def litt_veerisele(read):
    """FONDUE: kirjade viitetäht „litt. D.“ on pildil VEERISEL, GT-s tavarida või põhireaga kokku sulanud (ALTO-s
    sõnade asukohta pole). Kasutaja leid 07.12 (lk 130, 150). Üksik rida → <m>; rea algus, kui rida algab põhiveerust
    vasakul; rea lõpp (parem veeris) → eraldi <m> sama rea ette. Tekstisisene „Sub litt. A.“ jääb."""
    pohi = sorted(r[2] for r in read if r[0] == "t")
    if not pohi:
        return read
    med = pohi[len(pohi) // 2]
    out = []
    for liik, y, x, h, t in read:
        if liik != "t":
            out.append((liik, y, x, h, t)); continue
        if re.fullmatch(_LITT, t):
            out.append(("m", y, x, h, t)); continue
        m = re.fullmatch(rf"({_LITT})\s+(.+)", t)
        if m and x < med - 120:
            out += [("m", y, x, h, m.group(1)), ("t", y, x, h, m.group(2))]; continue
        m = re.fullmatch(rf"(.+?)\s+({_LITT})¬?", t)
        if m and not re.search(r"(?i)\bsub$", m.group(1)):
            out += [("m", y, x, h, m.group(2)), ("t", y, x, h, m.group(1))]; continue
        out.append((liik, y, x, h, t))
    return out


def pooratud_read(s):
    """Ridade arv, mille baasjoon on püsti (|dy| > |dx|) või tagurpidi (dx < 0) — 90°/180° pööratud tekst."""
    r = ET.fromstring(s.encode("utf-8"))
    n = 0
    for tl in _kids(r, "TextLine"):
        bl = [c for c in tl if _ln(c) == "Baseline"]
        if not bl:
            continue
        p = [tuple(int(float(v)) for v in q.split(",")) for q in (bl[0].get("points") or "").split() if "," in q]
        if len(p) >= 2:
            dx, dy = p[-1][0] - p[0][0], p[-1][1] - p[0][1]
            n += abs(dy) > abs(dx) or dx < 0
    return n


def loe_alto(s):
    r = ET.fromstring(s.encode("utf-8"))
    sildid = {t.get("ID"): t.get("LABEL") for t in _kids(r, "OtherTag")}
    out = []
    for b in _kids(r, "TextBlock"):
        liik = _liik(*[sildid.get(t) for t in (b.get("TAGREFS") or "").split()])
        if liik is None:
            continue
        for tl in _kids(b, "TextLine"):
            sonad = []
            for c in tl:
                if _ln(c) == "String":
                    sonad.append(c.get("CONTENT") or "")
                elif _ln(c) == "HYP":
                    sonad[-1:] = [(sonad[-1] if sonad else "") + (c.get("CONTENT") or "")]
            t = re.sub(r"\s+", " ", " ".join(sonad)).strip()
            if t:
                out.append((liik, int(float(tl.get("VPOS") or 0)), int(float(tl.get("HPOS") or 0)),
                            int(float(tl.get("HEIGHT") or 0)), t))
    return out


def kokku(read):
    """Ridade nimekiri → tekst: <fw> esimeseks, <m> esimese samal kõrgusel/allpool oleva põhirea ette."""
    pohi = [r for r in read if r[0] == "t"]
    if not pohi:
        return ""
    hs = sorted(r[3] for r in pohi if r[3] > 0)
    tol = (hs[len(hs) // 2] if hs else 0) / 2
    tulem = [f"<fw>{r[4]}</fw>" for r in read if r[0] == "fw" and len(r[4]) <= 12]
    pohi_t = [r for r in read if r[0] == "t"] + [r for r in read if r[0] == "fw" and len(r[4]) > 12]
    veeris = sorted((r for r in read if r[0] == "m"), key=lambda r: r[1])
    ees = {}
    for v in veeris:
        k = next((i for i, p in enumerate(pohi_t) if p[1] >= v[1] - tol), len(pohi_t))
        ees.setdefault(k, []).append(f"<m>{v[4]}</m>")
    for i, p in enumerate(pohi_t):
        tulem += ees.get(i, []) + [p[4]]
    tulem += ees.get(len(pohi_t), [])
    return "\n".join(tulem)


def teisenda(t, cfg, stat):
    t = re.sub(r"(?<=\w)[-⸗=]$", "¬", t, flags=re.M)
    t = re.sub(r"^¬", "", t, flags=re.M)            # FONDUE: poolitus mõlemale poole (welche¬ / ¬em) → ainult lõppu
    t = re.sub(r"(?<=\w)⸗(?=\w)", "-", t)            # sõnasisene sidekriips: v7-s '-' (7 381) — mkn ⸗ → -
    t, n = makroniks(t); stat["makron"] += n
    if cfg.get("u_kaar"):
        t2 = u_kaar(t); stat["u-kaar"] += sum(1 for a, b in zip(t, t2) if a != b); t = t2
    if cfg.get("toimetaja"):
        t = toimetaja_valja(t)
    return t


def pilt(xml, cfg, nimi, stat):
    if "pilt" in cfg:
        return cfg["pilt"](xml)
    p = IMG_CACHE / cfg["_nimi"] / nimi
    if p.exists() and p.stat().st_size > 0:
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = urllib.request.urlopen(cfg["url"](xml), timeout=180).read()
    except Exception as e:
        stat["allalaadimine ebaõnnestus"] += 1
        print(f"  VIGA pilt {nimi}: {e}")
        return None
    tmp = p.with_suffix(".part"); tmp.write_bytes(data); tmp.rename(p)
    stat["alla laaditud"] += 1
    time.sleep(1)
    return p


def jarjenr_kontroll(lehed, tsv, stat):
    """mkn: lehenumber failijärjekorra JA mudeli lugemi vastu (kasutaja 07.12: GT luges numbreid valesti — pildil
    „11.“, GT „41.“; „20.“ → „90.“; osal lehtedel number puudu või prügi „.“, „1ch.“, „14.1.“).
    Oodatav e = faili nr − dokumendi valdav nihe. Muudetakse ainult siis, kui KAKS allikat ühtivad:
    järjestus + mudel (parandus/lisamine) või järjestus + GT ise (pealkirjaga kokku kirjutatud number lahku).
    GT == mudel jääb alles (järjestuse katkestus); kõik muud lahknevused → leht välja."""
    mud = {}
    for l in open(tsv, encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            n, _, nr = l.rstrip("\n").partition("\t")
            mud[n] = int(nr) if nr else None
    def nr(t):
        m = re.match(r"<fw>(\d+)\.?</fw>", t)
        return int(m.group(1)) if m else None
    nihked = defaultdict(Counter)
    for x, n, t, dok in lehed:
        if nr(t) is not None:
            nihked[dok][int(Path(x).stem) - nr(t)] += 1
    uus = []
    for x, n, t, dok in lehed:
        if not nihked[dok]:
            uus.append((x, n, t, dok)); continue
        e = int(Path(x).stem) - nihked[dok].most_common(1)[0][0]
        m, g, L = mud.get(n), nr(t), t.split("\n")
        fw = f"<fw>{e}.</fw>"
        if g is not None:
            if g == e or g == m:
                pass
            elif m == e:
                L[0] = fw; stat["lehenumber parandatud (järjestus + mudel)"] += 1
            else:
                stat["välja: lehenumber kahtlane (GT ≠ järjestus ≠ mudel)"] += 1; continue
        else:
            a = re.match(rf"{e}\.\s+(\S.*)$", L[0])
            b = re.match(rf"(.*\S)\s*\b{e}\.$", L[0])
            if a or b:
                L[0:1] = [fw, (a or b).group(1)]; stat["lehenumber pealkirjast lahku (järjestus + GT)"] += 1
            elif m == e:
                if L[0].startswith("<fw>") or (len(L[0].strip()) <= 5 and not re.search(r"[^\W\d_]{3}", L[0])):
                    L[0] = fw; stat["lehenumber prügirea asemele (järjestus + mudel)"] += 1
                else:
                    L.insert(0, fw); stat["lehenumber lisatud (järjestus + mudel)"] += 1
        uus.append((x, n, "\n".join(L), dok))
    return uus


def ehita(nimi, kuiv):
    cfg = dict(ALLIKAD[nimi]); cfg["_nimi"] = nimi
    xs = sorted(glob.glob(str(RAW / cfg["glob"])))
    stat = Counter()
    lehed = []                                         # (xml, nimi, tekst, dok)
    for x in xs:
        dok = cfg["dok"](x)
        if dok in cfg.get("valja_dok", set()) and not cfg.get("holdout_lehed"):
            stat["välja: holdout-dokument"] += 1; continue
        s = open(x, encoding="utf-8").read()
        if cfg.get("jata_sulud") and "〚" in s:
            stat["välja: 〚〛 toimetaja märgend"] += 1; continue
        read = loe_alto(s) if re.search(r"<(?:\w+:)?alto\b", s[:3000], re.I) else loe_page(s, cfg.get("geom_veeris", False), cfg.get("fw_ylal", False))
        if cfg.get("poore_valja") and pooratud_read(s):
            # Fanny: ümbrikud/aadressiväljad ja külje peale kirjutatud järelsõnad (baasjoon püsti või tagurpidi) —
            # pööratud tekst segab lugemisjärjekorda ja mudel loeb seda halvasti (kasutaja 07.12) → leht välja
            stat["välja: pööratud tekst (ümbrik/külgkiri)"] += 1; continue
        if cfg.get("geom_veeris") and any(re.fullmatch(r":\S+:", r[4]) for r in read):
            # Bozen: interlineaarne lisandus eraldi reana „:soll:“, sisestuskoht teadmata → <add> kohta ei saa → leht välja
            stat["välja: interlineaar :sõna: eraldi real"] += 1; continue
        if cfg.get("esinumber_valja") and read and re.fullmatch(r"\d{1,4}\.?", read[0][4]):
            # FONDUE: esimene „rida“ on number, mida pildil POLE (P1120150 „11“, P1120167 „2“; kasutaja leid 07.12)
            # — muidu teeks v8 fw_kuju sellest <fw> ja õpetaks olematut lehenumbrit
            read = read[1:]; stat["esimene numbririda maha (pildil pole)"] += 1
        if cfg.get("litt_veeris"):
            read = litt_veerisele(read)
        t = kokku(read)
        if not t.strip():
            stat["välja: GT-ta leht"] += 1; continue
        t = teisenda(t, cfg, stat)
        if t is None:
            stat["välja: toimetaja nurksulg (liigitamata)"] += 1; continue
        n = cfg["nimi"](x) if "nimi" in cfg else f"{nimi}_{Path(x).stem}{'.JPG' if False else '.jpg'}"
        lehed.append((x, n, t, dok))
    if cfg.get("jarjenr_kontroll"):
        lehed = jarjenr_kontroll(lehed, cfg["jarjenr_kontroll"], stat)
    # holdout
    ho = set()
    if cfg.get("holdout_lehed"):
        hl = {os.path.basename(l.strip().split("\t")[-1]) for l in open(cfg["holdout_lehed"]) if l.strip() and not l.startswith("#")}
        uus = []
        for l in lehed:
            if l[1] in hl:
                ho.add(l[1]); uus.append(l)
            elif l[3] in cfg["valja_dok"]:
                stat["välja: holdout-dokumendi muu leht"] += 1
            else:
                uus.append(l)
        lehed = uus
    elif cfg.get("holdout"):
        osa, n = cfg["holdout"]
        rnd = random.Random(SEED)
        if osa:                                         # n lehte nimetatud dokumendist/jaotisest
            ho = {l[1] for l in rnd.sample([l for l in lehed if l[3] == osa], n)}
        else:                                           # terved dokumendid, kuni ≥ n lehte (kuni 2n)
            doks = sorted({l[3] for l in lehed}); rnd.shuffle(doks)
            for d in doks:
                if len(ho) >= n:
                    break
                dl = {l[1] for l in lehed if l[3] == d}
                if len(ho) + len(dl) <= 2 * n:          # suur dokument (Fanny 2 köidet) jääb vahele
                    ho |= dl
            if len(ho) < n:                             # sobivat dokumenti pole → juhuslikud lehed
                ho |= {l[1] for l in rnd.sample([l for l in lehed if l[1] not in ho], n - len(ho))}
    nimed = Counter(l[1] for l in lehed)
    if any(v > 1 for v in nimed.values()):
        sys.exit(f"nimekonflikt: {[k for k, v in nimed.items() if v > 1][:5]}")
    ridu = sum(l[2].count("\n") + 1 for l in lehed)
    print(f"{nimi}: xml {len(xs)} → lehti {len(lehed)} ({ridu} rida), holdout {len(ho)} lk, "
          f"dokumente {len({l[3] for l in lehed})}; " + ", ".join(f"{k} {v}" for k, v in stat.items() if v))
    mg = Counter(m for l in lehed for m in re.findall(r"<(m|fw)>", l[2]))
    print(f"  märgendid: {dict(mg)}; ¬ {sum(l[2].count('¬') for l in lehed)}; erimärgid: "
          f"{Counter(c for l in lehed for c in l[2] if not c.isascii() and not c.isalpha()).most_common(10)}")
    if kuiv:
        for l in random.Random(1).sample(lehed, min(3, len(lehed))):
            print(f"--- {l[1]} ({l[3]})\n{l[2][:350]}")
        return
    O = Path("data") / nimi
    if O.exists() and any(O.iterdir()):
        sys.exit(f"{O} ei ole tühi — nimeta ümber või kustuta enne käsitsi")
    (O / "images").mkdir(parents=True, exist_ok=True)
    kirjas = []
    for i, (x, n, t, dok) in enumerate(lehed):
        p = pilt(x, cfg, n, stat)
        if p is None:
            continue
        dst = O / "images" / n
        try:
            os.link(p, dst)
        except OSError:
            import shutil; shutil.copy2(p, dst)
        kirjas.append((n, t))
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(lehed)}", flush=True)
    with open(O / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"])
        for n, t in kirjas:
            w.writerow([f"images/{n}", t, nimi])
    (O / "holdout.txt").write_text(f"# {nimi} holdout (build_gt_allikad.py, seed {SEED})\n"
                                   + "".join(n + "\n" for n, _ in kirjas if n in ho))
    (O / "SOURCE.txt").write_text(f"{cfg['markus']}\nglob: {RAW / cfg['glob']}\nlehti: {len(kirjas)}, holdout {len(ho)}\n"
                                  + "".join(f"{k}\t{v}\n" for k, v in stat.items()))
    print(f"valmis: {O} ({len(kirjas)} lehte; {dict(stat)})")


def main():
    if "--nimekiri" in sys.argv:
        for k, c in ALLIKAD.items():
            print(f"{k:14} {'olemas' if (Path('data') / k / 'metadata.csv').exists() else '—':7} {c['markus']}")
        return
    if "--allikas" not in sys.argv:
        sys.exit(__doc__)
    ehita(sys.argv[sys.argv.index("--allikas") + 1], "--kuiv" in sys.argv)


if __name__ == "__main__":
    main()
