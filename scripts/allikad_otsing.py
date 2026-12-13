#!/usr/bin/env python3
"""Treeningmaterjali allikate (pool)automaatne register (24.11.2026).

Miks: Rahvusarhiivi CC0 GT (HF Rahvusarhiiv/et_handwriting_*, olemas 07.2025 / 03.2026) jäi käsitsi kammides
nägemata — otsiti tollase fookuse järgi (kurrent, saksa, rootsi), HF veebiotsing kärbib ja sorteerib
populaarsuse järgi. Register annab pideva ülevaate: mis on läbi vaadatud, mis kasutusel, mis tagasi lükatud
(põhjusega) ja mis on uut.

Allikad: HF Hub API (otsingusõnad + organisatsioonid + image-to-text keelefiltrid), HTR-Unitedi kataloog ja
HTR/OCR-mudelite kaartide viited treeningandmetele (HF-andmestikud + Zenodo/GitHub/Transkribus lingid, platvorm „viide").
Ühendamine: olemasoleva kirje `olek`/`põhjus`/`esmanähtud` jäävad; uus kirje → olek „uus" (skoor ≥ LAVI)
või „ebaoluline". Tase (leht/rida/?) andmestiku kaardi ja nime järgi; reapõhine → „ebaoluline" (kasutaja 24.11:
treenime terveid lehti, read ei sobi). Olekud: kasutusel, tagasi, ootel, meeles (sobib, aga praegu mitte — nt taani keel), vaadatud (käsitsi, otsus
kirjata), uus, ebaoluline.
Käsitsi muudetakse registris AINULT veerge `olek` ja `põhjus` (TSV); skript ülejäänut uuendab.
Kontrollitud litsents käib skripti `LITSENTS_KASITSI`-sse (muidu kirjutab automaatväli selle üle).

  python3 scripts/allikad_otsing.py              # uuenda docs/allikad-register.tsv, prindi uued
  python3 scripts/allikad_otsing.py --kuiv       # ainult prindi
Korduv kontroll (nt kord kuus): sama käsk; „uus" olekuga read = läbi vaatamata.
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

Q = Path(__file__).resolve().parents[1]
REG = Q / "docs" / "allikad-register.tsv"
LAVI = 4
VALJAD = ["id", "platvorm", "nimi", "url", "tase", "keeled", "ajastu", "kiri", "litsents", "maht", "loodud", "muudetud",
          "skoor", "olek", "põhjus", "esmanähtud", "viimati_nähtud"]
UA = {"User-Agent": "allikad-register/1.0"}

OTSING = ["handwrit", "htr", "transkribus", "page-xml", "pagexml", "alto", "manuscript", "archive", "archival",
          "historical", "kurrent", "fraktur", "gothic", "sütterlin", "suetterlin", "palaeograph", "paleograph",
          "early modern", "medieval", "ocr-gt", "ground truth", "court records", "parish", "notarial"]
ORGS = ["Riksarkivet", "Kansallisarkisto", "Rahvusarhiiv", "aarhus-city-archives", "dh-unibe", "fgho", "Teklia",
        "CATMuS", "biglam", "SBB", "KBLab", "NbAiLab", "impresso-project", "Arkivverket", "rigsarkivet",
        "ubffm", "mpilhlt", "HTR-United", "ONB", "BnL", "KBNLresearch", "dhlab-epfl", "ubtue", "DenisaBumba"]
KEELED_HF = ["de", "sv", "la", "et", "fi", "da", "no", "nb", "nl", "lv", "lt", "pl"]
HUVI_KEELED = {"de", "deu", "ger", "gmh", "goh", "sv", "swe", "la", "lat", "et", "est", "fi", "fin", "da", "dan",
               "no", "nor", "nb", "nob", "nn", "nl", "nld", "dum", "lv", "lav", "lt", "lit", "pl", "pol", "fr", "fra"}
POS = re.compile(r"handwrit|htr|manuscri|kurrent|gothic|sütterlin|suetterlin|fraktur|archiv|transkribus|page-?xml|"
                 r"alto|historic|palaeo|paleo|medieval|early.?modern|court|parish|chronicle|letter|charter", re.I)
NEG = re.compile(r"\biam\b|math|latex|receipt|invoice|chinese|japanese|arabic|hindi|bangla|bengali|khmer|vietnam|"
                 r"korean|captcha|signature|mnist|digit|synthetic|formula|screenshot|chart|table-?qa|license.?plate|"
                 r"medical|prescription|urdu|persian|thai|tamil|telugu|sanskrit|amharic|cyrillic.?modern", re.I)

# Algtäitmine (SEIS / kurrent-andmestikud.md / truki-andmestikud.md, 24.11): kasutusel ja tagasi lükatud
KASUTUSEL = {
    "hf:dh-unibe/image-text_kurrent-xix": "kurrent: xix_read_*",
    "hf:dh-unibe/image-text_aaeb-xiv-xvii": "kurrent: aaeb_xiv_xvii",
    "hf:dh-unibe/image-text_bullinger-autoren": "kurrent: bullinger_autoren",
    "hf:dh-unibe/image-text_koenigsfelden-adhr-colmar": "kurrent: koenigsfelden_adhr",
    "hf:fgho/hanse-kurrent-xvi-rawxml": "kurrent: hanse_kurrent_xvi",
    "hf:Riksarkivet/svea_hovratt_seg": "kurrent: svea_hovratt_seg",
    "hf:Riksarkivet/trolldomskommissionen_seg": "kurrent: trolldomskommissionen_seg",
    "hf:Riksarkivet/krigshovrattens_dombocker_seg": "kurrent: krigshovrattens_seg",
    "hf:Riksarkivet/jonkopings_radhusratts_och_magistrat_seg": "kurrent: jonkopings_seg",
    "hf:Riksarkivet/gota_hovratt_seg": "kurrent: gota_hovratt_seg",
    "hf:Riksarkivet/bergskollegium_relationer_och_skrivelser_seg": "kurrent: bergskollegium_rel_seg",
    "hf:Riksarkivet/bergskollegium_advokatfiskalskontoret_seg": "kurrent: bergskollegium_adv_seg",
    "hf:Rahvusarhiiv/et_handwriting_complete": "kurrent v7: ra_et (kärbitud, scripts/ra_et_gt.py)",
    "hf:DenisaBumba/htr_leibniz_dataset_v1": "kurrent: leibniz_clean/val",
    # 13.12: võti oli vale (15303243 = Hofdiarium 1673; dresdner_1665 = 14356190) ja kuju ei klappinud htru-ID-ga
    "htru:https://doi.org/10.5281/zenodo.14356190": "kurrent: dresdner_1665",
    "hf:fgho/hanse-kurrent-xvii-rawxml": "kurrent: hanse_kurrent_xvii",
    "url:github:ubtue/ground-truth": "kurrent: senatsprotokolle",
    "htru:https://zenodo.org/record/4780947#.YhN5pVvMLUQ": "kurrent: gwalther_1540",
}
TAGASI = {
    "hf:Riksarkivet/frihetstidens_utskottshandlingar_seg": "tühjad transkriptsioonid (segmenteeritud, transkribeerimata)",
    "htru:10.5281/zenodo.17252677": "reatasemel; sama DTA materjal on v4-s lehe tasemel DTA TEI-st",
    "htru:10.5281/zenodo.19728926": "BullingerDB: binariseeritud pildid, sama sisu mis bullinger_autoren, 99,8 GB",
    "hf:aarhus-city-archives/historical-danish-handwriting": "enamus ladina kirjas (Taani loobus kurrentist ~1880), "
        "taani keel võib segada; kasutatav ainult kurrendiperiood 1841–1880 eraldatuna",
    "hf:Rahvusarhiiv/et_handwriting_recognition": "reatasemel, sama materjal mis et_handwriting_complete",
    "hf:Rahvusarhiiv/et_handwriting_segmentation": "segmenteerimine, sama materjal mis et_handwriting_complete",
}

# Käsitsi kontrollitud litsentsid (13.12, mudeli avaldamiseks). Kirjutavad üle HF/HTR-Unitedi/Zenodo
# automaatse välja, mis on siin puudu või vale. Allikas sulgudes; vastuolu korral kehtib rangem.
_RIKS = "märkimata (HF kaart ja laadimisskript ilma litsentsita; Riksarkiveti oma mudelid samal andmel " \
        "Apache-2.0) — küsida Riksarkivetilt [13.12]"
LITSENTS_KASITSI = {
    "hf:Riksarkivet/bergskollegium_advokatfiskalskontoret_seg": _RIKS,
    "hf:Riksarkivet/bergskollegium_relationer_och_skrivelser_seg": _RIKS,
    "hf:Riksarkivet/gota_hovratt_seg": _RIKS,
    "hf:Riksarkivet/jonkopings_radhusratts_och_magistrat_seg": _RIKS,
    "hf:Riksarkivet/krigshovrattens_dombocker_seg": _RIKS,
    "hf:Riksarkivet/svea_hovratt_seg": _RIKS,
    "hf:Riksarkivet/trolldomskommissionen_seg": _RIKS,
    "url:github:bertsky/mkn-kurrent-gt": "CC-BY-SA-4.0 (repo LICENSE.md; README ütleb PublicDomainMark 1.0 — "
                                          "vastuolu, kehtib rangem) [13.12]",
    "url:github:fondue-htr/fondue-de-mss-18": "CC-BY-2.0 märgendus (README; pildid kuuluvad digiraamatukogudele) [13.12]",
    "htru:https://zenodo.org/record/4780947#.YhN5pVvMLUQ": "CC-BY-NC-4.0 (repo LICENSE; HTR-United CC-BY 4.0, Zenodo "
                                                            "other-open — kehtib rangem) [13.12]",
    "url:github:ubtue/ground-truth": "CC0-1.0 (Senatsprotokolle/README.md) [13.12]",
    "url:dta:kosmos": "CC-BY-4.0 (kõigi 9 TEI <licence>) [13.12]",
    "url:dta:geusau": "CC-BY-4.0 (TEI <licence>) [13.12]",
    "url:dta:sanders": "CC-BY-SA-4.0 (171 kirja TEI <licence>); sanders_schliemann2_1881 CC-BY-NC-3.0-DE "
                       "(v8-s 6 lk) [13.12]",
    "oma:vutt": "oma (TÜ raamatukogu: skaneeringud + inimkinnitatud transkriptsioon)",
    "oma:kantiana": "pildid oma (VUTT); tekst Kant AA X–XII 2. trükk (1922, avalik) korpora.org kaudu, "
                    "VUTT-is parandatud; korpora.org kasutustingimusi lehel ei ole [13.12]",
    "oma:klinger": "pildid oma (VUTT); tekst Riegeri editsioon (19. saj, avalik), VUTT-is parandatud",
    "oma:jogever_ilias": "oma (VUTT-i varasem Transkribuse töö)",
    "oma:gezelius": "TÜ projektid PUT 132 / Helleno-Nordica (PI J. Päll) — avaldamisel kooskõlastada",
}


def hf_get(path, **params):
    url = "https://huggingface.co/api/" + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 — võrguviga: proovi uuesti, siis jäta vahele
            if getattr(e, "code", 0) and 400 <= e.code < 500:   # privaatne/puudub — kordus ei aita
                print(f"  HF {e.code} {path}", file=sys.stderr); return []
            if k == 3:
                print(f"  HF viga {url}: {e}", file=sys.stderr); return []
            time.sleep(3 * (k + 1))


RIDA = re.compile(r"(?:^|[-_/ ])lines?(?:$|[-_ ])|line[- ]level|text[- ]lines?|cropped lines|line images|"
                  r"reatasem|line segment|single[- ]line", re.I)
LEHT = re.compile(r"full[- ]page|page[- ]level|whole page|page images|double[- ]page|page[- ]?xml|alto|"
                  r"lehepõhi|entire page|scanned pages|page scans", re.I)


def tase(nimi, kaart):
    """leht / rida / leht+rida / ? — kasutaja 24.11: reapõhine ei sobi (treenime terveid lehti)."""
    r = bool(RIDA.search(nimi) or RIDA.search(kaart)); l = bool(LEHT.search(nimi) or LEHT.search(kaart))
    return "leht+rida" if r and l else "rida" if r else "leht" if l else "?"


def kaart(i):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://huggingface.co/datasets/{i}/raw/main/README.md",
                                                           headers=UA), timeout=30) as r:
            return r.read().decode("utf-8", "replace")[:20000]
    except Exception:  # noqa: BLE001
        return ""


def hf_kirje(d):
    t = d.get("tags") or []
    keeled = sorted({x.split(":", 1)[1] for x in t if x.startswith("language:")})
    lits = next((x.split(":", 1)[1] for x in t if x.startswith("license:")), "")
    maht = next((x.split(":", 1)[1] for x in t if x.startswith("size_categories:")), "")
    tekst = " ".join([d["id"], " ".join(t)])
    pilt = "modality:image" in t or "task_categories:image-to-text" in t or "task_categories:image-to-image" in t
    return {"id": "hf:" + d["id"], "platvorm": "huggingface", "nimi": d["id"],
            "url": "https://huggingface.co/datasets/" + d["id"], "keeled": ",".join(keeled), "ajastu": "",
            "kiri": "", "litsents": lits, "maht": maht, "loodud": (d.get("createdAt") or "")[:10],
            "muudetud": (d.get("lastModified") or "")[:10], "_tekst": tekst, "_keeled": set(keeled), "_pilt": pilt}


def htru_kirjed():
    import yaml
    url = "https://raw.githubusercontent.com/HTR-United/htr-united/master/htr-united.yml"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        kat = yaml.safe_load(r)
    out = []
    for e in kat:
        u = str(e.get("url", "")); keeled = [str(x) for x in (e.get("language") or [])]
        t = e.get("time") or {}
        maht = "; ".join(f"{v.get('count')} {v.get('metric')}" for v in (e.get("volume") or []) if isinstance(v, dict))
        out.append({"id": "htru:" + u, "platvorm": "htr-united", "nimi": str(e.get("title", "")),
                    "url": u if u.startswith("http") else "https://doi.org/" + u, "keeled": ",".join(keeled),
                    "ajastu": f"{t.get('notBefore', '')}–{t.get('notAfter', '')}",
                    "kiri": f"{','.join(s.get('iso', '') for s in (e.get('script') or []) if isinstance(s, dict))} "
                            f"{e.get('script-type', '')}".strip(),
                    "litsents": ", ".join(str(x.get("name", "")) for x in (e.get("license") if isinstance(
                        e.get("license"), list) else [e.get("license") or {}]) if isinstance(x, dict)),
                    "maht": maht, "loodud": "",
                    "muudetud": "", "_tekst": f"{e.get('title', '')} {e.get('description', '')} handwrit",
                    "_keeled": set(keeled), "_aeg": t, "_pilt": True})
    return out


ARHIIVID = {"Riksarkivet", "Kansallisarkisto", "Rahvusarhiiv", "aarhus-city-archives", "Arkivverket", "rigsarkivet",
            "RA-Data-Science", "dh-unibe", "SBB", "ONB", "BnL", "KBNLresearch", "ubtue", "mpilhlt"}


def skoor(k):
    s = 0
    if k["platvorm"] == "huggingface" and k["nimi"].split("/")[0] in ARHIIVID:
        s += 4      # arhiivide/raamatukogude andmestikel sageli märgendid puudu (Kansallisarkisto/finnish_court_records jäi 24.11 nägemata)
    if k["_keeled"] & HUVI_KEELED:
        s += 3
    s += min(3, len(set(m.group(0).lower() for m in POS.finditer(k["_tekst"]))))
    if NEG.search(k["_tekst"]):
        s -= 5
    if not k.get("_pilt"):
        s -= 3          # pilte pole (tekstikorpus, heli, tabel) — HTR-iks kõlbmatu
    aeg = k.get("_aeg") or {}
    try:
        if int(str(aeg.get("notAfter", "9999"))[:4]) <= 1950:
            s += 2
    except ValueError:
        pass
    return s


MUDEL_OTSING = ["htr", "trocr", "handwrit", "kurrent", "fraktur", "transkribus", "manuscript", "pylaia", "kraken",
                "historical ocr", "historic", "palaeo", "paleo", "medieval", "gothic", "archiv"]
VIIDE_HF = re.compile(r"huggingface\.co/datasets/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)")
VIIDE_MUU = re.compile(r"https?://(?:doi\.org/10\.5281/zenodo\.\d+|zenodo\.org/records?/\d+|github\.com/[A-Za-z0-9_.-]+/"
                       r"[A-Za-z0-9_.-]+|readcoop\.eu/[^\s)\]]+|transkribus\.eu/[^\s)\]]+)")


def _mudeli_kaart(mid):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://huggingface.co/{mid}/raw/main/README.md",
                                                           headers=UA), timeout=30) as r:
            return mid, r.read().decode("utf-8", "replace")[:30000]
    except Exception:  # noqa: BLE001
        return mid, ""


HUVI_VIIDE = re.compile(r"kurrent|german|deutsch|swed|svensk|riksark|latin|histor|archiv|transkribus|medieval|"
                        r"fraktur|gothic|finn|kansallis|estoni|nordic|bullinger|unibe|zurich|bern|fondue|"
                        r"early.?modern|xix|xviii|xvii|xvi|mss|charter|chronic", re.I)


KOOD = re.compile(r"github\.com/(huggingface|unslothai|open-mmlab|PaddlePaddle|tesseract-ocr|mittagessen|microsoft|"
                  r"cg123|roboflow|opendatalab|bebechien|ganji15|Kansallisarkisto-AI|thodel|Jason9339|AI-Riksarkivet|"
                  r"DeguShi|AIStream-Peelout|Belval|AndSonder|CrispStrobe|Borg93|0xk0ry|DAIR-Group|Aimaghsoodi|"
                  r"WHaverals|project-AIDA|DialecticalHTR)\b", re.I)


def zenodo_info(num):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://zenodo.org/api/records/{num}", headers=UA),
                                    timeout=30) as r:
            m = json.load(r).get("metadata", {})
        return (m.get("title", ""), (m.get("resource_type") or {}).get("type", ""),
                (m.get("license") or {}).get("id", ""), ",".join(m.get("language", []) if isinstance(m.get("language"), list) else [m.get("language") or ""]))
    except Exception:  # noqa: BLE001
        return ("", "", "", "")


def kanoon(u):
    """Ühine võti üle platvormide: Zenodo number / GitHubi omanik/repo (HTR-United kasutab DOI-d)."""
    m = re.search(r"zenodo[./](?:org/records?/)?(\d+)", u)
    if m:
        return "zenodo:" + m.group(1)
    m = re.search(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_-]+)", u)
    return "github:" + m.group(1).lower().removesuffix(".git") if m else u


def mudelite_viited():
    """Punkt C (24.11): HTR/OCR-mudelite kaardid viitavad treeningandmetele (RA mudelikaart oleks viinud RA
    andmestikuni). Ainult pildist-tekstiks mudelid (pipeline image-to-text / image-text-to-text või märgend
    ocr/htr/handwrit) — muidu tõid „historic"/„archiv" tuhandeid keelemudeleid (esimene jooks > 25 min).
    → {andmestik: {"mudelid": set, "hf": bool}}; HF-andmestik = id, muu = URL."""
    from concurrent.futures import ThreadPoolExecutor
    mudelid = {}
    for q in MUDEL_OTSING:
        for m in hf_get("models", search=q, limit=1000):
            mudelid.setdefault(m["id"], m)
    for o in ORGS:
        for m in hf_get("models", author=o, limit=1000):
            mudelid.setdefault(m["id"], m)
    def htr(m):
        t = " ".join(m.get("tags") or []).lower()
        return (m.get("pipeline_tag") in ("image-to-text", "image-text-to-text")
                or re.search(r"\bocr\b|htr|handwrit|trocr|kraken|pylaia|transkribus", t + " " + m["id"].lower()))
    valik = [mid for mid, m in mudelid.items() if htr(m)]
    print(f"mudeleid {len(mudelid)}, neist pildist-tekstiks {len(valik)} — loen kaarte …", file=sys.stderr)
    viited = {}
    with ThreadPoolExecutor(16) as ex:
        for n, (mid, t) in enumerate(ex.map(_mudeli_kaart, valik), 1):
            if n % 200 == 0:
                print(f"  kaarte {n}/{len(valik)}", file=sys.stderr)
            if not t:
                continue
            esi = re.match(r"^---(.*?)---", t, re.S)          # kaardi päis: datasets: [- a/b, …]
            hf = set(VIIDE_HF.findall(t))
            if esi:
                blok = re.search(r"^datasets:\s*\n((?:\s*-\s*\S+\s*\n)+)", esi.group(1), re.M)
                if blok:
                    hf |= {x.strip().strip("'\"") for x in re.findall(r"-\s*(\S+)", blok.group(1)) if "/" in x}
            for d in hf:
                viited.setdefault(d, {"mudelid": set(), "hf": True})["mudelid"].add(mid)
            for u in set(VIIDE_MUU.findall(t)):
                viited.setdefault(u.rstrip(".,"), {"mudelid": set(), "hf": False})["mudelid"].add(mid)
    print(f"viidatud andmestikke {len(viited)}", file=sys.stderr)
    return viited


def main():
    kuiv = "--kuiv" in sys.argv
    leitud = {}
    for q in OTSING:
        for d in hf_get("datasets", search=q, limit=1000):
            leitud.setdefault(d["id"], d)
    for o in ORGS:
        for d in hf_get("datasets", author=o, limit=1000):
            leitud.setdefault(d["id"], d)
    for kl in KEELED_HF:
        for d in hf_get("datasets", filter=["task_categories:image-to-text", f"language:{kl}"], limit=1000):
            leitud.setdefault(d["id"], d)
    viited = {} if "--ilma-mudeliteta" in sys.argv else mudelite_viited()
    for d, v in viited.items():
        if v["hf"] and d not in leitud:
            info = hf_get(f"datasets/{d}")
            if isinstance(info, dict) and info.get("id"):
                leitud[info["id"]] = info
    kirjed = [hf_kirje(d) for d in leitud.values()]
    for k in kirjed:
        mm = viited.get(k["nimi"], {}).get("mudelid")
        if mm:
            k["_viide"] = "viidatud mudelist: " + ", ".join(sorted(mm)[:3])
            k["_tekst"] += " handwrit"                    # HTR-mudeli treeningandmed → asjakohasuse märk
    teada = {kanoon(i.split(":", 1)[1]) for i in list(KASUTUSEL) + list(TAGASI)}
    lisa = {}
    for u, v in viited.items():
        if v["hf"]:
            continue
        kk = kanoon(u)
        mm = sorted(v["mudelid"])
        if kk in lisa:
            lisa[kk]["_mm"] |= set(mm); continue
        if kk in teada:
            continue                                     # juba registris kasutusel/tagasi (teise ID-ga)
        huvi = bool(HUVI_VIIDE.search(u + " " + " ".join(mm))) and not KOOD.search(u)
        nimi, lits, keel = u, "", ""
        if huvi and kk.startswith("zenodo:"):
            t, tyyp, lits, keel = zenodo_info(kk.split(":")[1])
            if tyyp and tyyp not in ("dataset", "other"):
                huvi = False                             # tarkvara/artikkel/mudel, mitte andmestik
            nimi = f"{t[:90]} [{tyyp}] {u}" if t else u
        lisa[kk] = {"id": "url:" + kk, "platvorm": "viide", "nimi": nimi, "url": u, "keeled": keel, "ajastu": "",
                    "kiri": "", "litsents": lits, "maht": "", "loodud": "", "muudetud": "",
                    # skoor: huvi korral LAVI (→ „uus"), muidu alla läve
                    "_tekst": "handwrit htr historic" if huvi else "", "_keeled": {"de"} if huvi else set(),
                    "_pilt": True, "_mm": set(mm)}
    for k in lisa.values():
        k["_viide"] = "viidatud mudelist: " + ", ".join(sorted(k.pop("_mm"))[:3])
    kirjed += list(lisa.values())
    try:
        hk = htru_kirjed()
        kirjed += hk
        htru_votmed = {kanoon(k["url"]) for k in hk}
        # mudelikaardi viide, mis on HTR-Unitedis olemas → ei dubleeri (sama Zenodo/GitHub)
        kirjed = [k for k in kirjed if not (k["platvorm"] == "viide" and k["id"][4:] in htru_votmed)]
    except Exception as e:  # noqa: BLE001
        print(f"HTR-United viga: {e}", file=sys.stderr)
    print(f"HF {len(leitud)}, HTR-United {sum(k['platvorm'] == 'htr-united' for k in kirjed)}", file=sys.stderr)

    vana = {r["id"]: r for r in csv.DictReader(open(REG, encoding="utf-8"), delimiter="\t")} if REG.exists() else {}
    esimene = not vana
    tana = date.today().isoformat()
    uued = []
    for k in kirjed:
        k["skoor"] = skoor(k)
        v = vana.get(k["id"])
        if v:
            k.update(olek=v["olek"], põhjus=v["põhjus"], esmanähtud=v["esmanähtud"], tase=v.get("tase", ""))
            if k["platvorm"] == "huggingface" and not k["tase"] and k["olek"] in ("uus", "ootel"):
                k["tase"] = tase(k["nimi"], kaart(k["nimi"]))
                if k["tase"] == "rida" and k["olek"] == "uus":
                    k.update(olek="ebaoluline", põhjus="reapõhine (kasutaja 24.11: read ei sobi)")
        elif k["id"] in KASUTUSEL:
            k.update(olek="kasutusel", põhjus=KASUTUSEL[k["id"]], esmanähtud=tana)
        elif k["id"] in TAGASI:
            k.update(olek="tagasi", põhjus=TAGASI[k["id"]], esmanähtud=tana)
        elif esimene and k["platvorm"] == "htr-united":
            k.update(olek="vaadatud", põhjus="kasutaja käsitsi (enne 24.11), otsus kirjata", esmanähtud=tana)
        else:
            olek, pohjus = ("uus", k.get("_viide", "")) if k["skoor"] >= LAVI else ("ebaoluline", k.get("_viide", ""))
            if olek == "uus" and k["platvorm"] == "huggingface":
                k["tase"] = tase(k["nimi"], kaart(k["nimi"]))
                if k["tase"] == "rida":
                    olek, pohjus = "ebaoluline", "reapõhine (kasutaja 24.11: read ei sobi)"
            k.update(olek=olek, põhjus=pohjus, esmanähtud=tana)
            if k["olek"] == "uus":
                uued.append(k)
        k["viimati_nähtud"] = tana
    # registris olnud, aga seekord leidmata (kustutatud / otsing ei leia) — jääb alles
    nahtud = {k["id"] for k in kirjed}
    kirjed += [dict(v) for i, v in vana.items() if i not in nahtud]
    for k in kirjed:
        if k["id"] in LITSENTS_KASITSI:
            k["litsents"] = LITSENTS_KASITSI[k["id"]]
    jrk = {"uus": 0, "ootel": 1, "meeles": 2, "kasutusel": 3, "tagasi": 4, "vaadatud": 5, "ebaoluline": 6}
    kirjed.sort(key=lambda k: (jrk.get(k["olek"], 9), -int(k["skoor"] or 0), k["id"]))
    if not kuiv:
        with open(REG, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=VALJAD, delimiter="\t", extrasaction="ignore")
            w.writeheader(); w.writerows(kirjed)
    from collections import Counter
    print("olekud:", dict(Counter(k["olek"] for k in kirjed)), file=sys.stderr)
    print(f"läbi vaatamata („uus“, skoor ≥ {LAVI}, mitte reapõhine): {sum(k['olek'] == 'uus' for k in kirjed)}"
          + ("" if kuiv else f" → {REG}"), file=sys.stderr)
    uued = [k for k in kirjed if k["olek"] == "uus"]
    for k in sorted(uued, key=lambda k: -int(k["skoor"]))[:80]:
        print(f"{int(k['skoor']):2d}  {k.get('tase', ''):9s} {k['nimi'][:62]:62s} {k['keeled'][:18]:18s} {k['maht']:12s} {k['loodud']}")


if __name__ == "__main__":
    main()
