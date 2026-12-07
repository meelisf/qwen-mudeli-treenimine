#!/usr/bin/env python3
"""VUTT-i Valmis käsikirjalehed → kurrendi allikas `vutt_kasikiri` (v8, 07.12.2026; SEIS §3.4n etapp 2a).

Reegel (kasutaja): VUTT-is „Valmis" = treeningus. Kurrendi poolel puudus selleks üldine tee — oma ehitaja oli
ainult Klingeril, Kantianal ja Vasaril. See skript võtab KÕIK ülejäänud käsikirjateoste (type Q87167) Valmis lehed.

Välja:
  * oma allikaga teosed (OMA_ALLIKAS) — need tulevad oma ehitajast, topelt oleks viga;
  * kogu `rahvusarhiiv-gt` (ra_et holdout + kontroll, VUTT PR #872) — holdout ei tohi treeningusse;
  * staatus ≠ Valmis, tühi tekst, tühja lehe märgendi vale vorm / segu (nagu build_vutt_dataset).
EI rakendata trüki poolitusväravat (ADR 0077, ⸗ <f>-i sees) — see on trüki reegel; käsikirjas on ⸗ → ¬
(07.12: värav viskas käsikirjast 52 lehte välja, ka Morgensterni kirjad).

Teisendus: kurrent_kuju.vutt_kurrendiks (clean_markup, ⸗/= → ¬, <catch> maha) → lühendusmärk makroniks
(lyhend_makron_trukk.puhasta, v.a eesti jt valvuriga keeled, VUTT ADR 0062) → kõik märgendid peale <m> <add> <fw>
maha (sisu jääb; kurrendi juhis lubab ainult neid) → tühi leht = EMPTY_PAGE_MARKER. Ühine yhtlusta/fw_kuju
rakendub hiljem build_kurrent_v8-s kõigile allikatele.
Holdout: ei ole (allikas ~100 lk, sedelkataloog + protokollid + seminaritööd — kõik treeningusse).
Pildid KOPEERITAKSE (mitte hardlink): snapshot'i faile jagavad hardlingid varasemate snapshot'idega.

  venv/bin/python scripts/build_vutt_kasikiri.py --kuiv     # statistika, ei kirjuta
  venv/bin/python scripts/build_vutt_kasikiri.py            # → data/vutt_kasikiri (sümlink /data/datasets alla)
  venv/bin/python scripts/build_vutt_kasikiri.py --vennaste # → data/vutt_vennaste (Parandatud, vennastekoguduse kogu)
"""
import csv, json, re, shutil, sys, unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kurrent_kuju import vutt_kurrendiks   # noqa: E402
from lyhend_makron_trukk import puhasta    # noqa: E402
from prompt import EMPTY_PAGE_MARKER       # noqa: E402

# --vennaste (v8, kasutaja 07.12): vennastekoguduse materjalide PARANDATUD lehed → allikas vutt_vennaste
# (transkribeerija märgib „Parandatud"; kohati normaliseerib, sest kõike ei saa välja lugeda — kasutaja otsustab
# pistekontrolli järel). Valmis lehed tulevad tavarežiimis (vutt_kasikiri), seega topelt ei teki.
VENNASTE = "--vennaste" in sys.argv
ALLIKAS = "vutt_vennaste" if VENNASTE else "vutt_kasikiri"
VALJA = Path("data") / ALLIKAS
STAATUSED = {"Parandatud"} if VENNASTE else {"Valmis"}
VENNASTE_KOGU = "vennastekoguduse-materjalid"
HOLDOUT_N = 10 if VENNASTE else 0                  # terved dokumendid, kuni ≥ N lehte (seed 3407)
RAW = Path("~/vutt-backups/latest/data").expanduser().resolve()   # lahendatakse KORRA → üks kindel snapshot
OMA_ALLIKAS = {
    "65fgpj": "kantiana_vutt (data/aa_kant/ehita_gt_vutt.py)",
    "t9zd42": "klinger_vutt", "szbnsm": "klinger_vutt", "671arc": "klinger_vutt", "ffqg7z": "klinger_vutt",
    "05nctg": "klinger_vutt",                      # (data/rieger/klapitus/ehita_gt_vutt.py)
    "jbc88t": "vasar_jbc88t (data/vasar/ehita_gt_vutt.py)",
}
VALJA_KOGUD = {"rahvusarhiiv-gt": "ra_et holdout/kontroll"}
VALVURIGA_KEELED = {"est", "et", "spa", "es", "por", "pt"}   # tilde = päris täht (ADR 0062 p 3)
LUBATUD = {"m", "add", "fw"}
MARGEND = re.compile(r"</?([a-zA-Z]+)\d*\b[^>]*?/?>")
TYHI_VARIANDID = {"tühi lehekülg", "tühi leht", "tühi lk", "tühi", "tyhi lehekylg", "empty page", "blank page",
                  "leer", "leere seite", "vacat"}
KUIV = "--kuiv" in sys.argv
# VUTT-i andmeviga (leitud 07.12): lühendusmärgi migratsioon (ADR 0062) tegi teostes, mille `languages` on tühi
# või ilma est-ita, õ → ō (sedelkataloog „pōhjal", „ōpetaja"). Selline leht treeningusse EI lähe, kuni VUTT-is
# parandatud. Muster = levinud eesti tüved ō-ga (ladina lühendid nō/cō ei sobi mustriga).
# Vennastekoguduse transkribeerija tavad (kasutaja otsus 07.12, SEIS §3.4n 2d):
#   {sõna} läbikriipsutus → sisu välja; [sõna] arvatav lugem → sulud maha, sõna jääb;
#   […] / [.] / [Sch...te] loetamatu ja sõna(laiendus) → leht välja (GT-st puuduks pildil olev / lisanduks puuduv tekst)
V_KRIIPS = re.compile(r" ?\{[^{}]*\}")
V_LOETAMATU = re.compile(r"\[[^\]]*\.\.[^\]]*\]|\[\.+\]|\[\s*\]")
V_LAIENDUS = re.compile(r"\w\([^()\s]+\)")
V_ARVATAV = re.compile(r"\[([^\[\]]+)\]")


def vennaste_sulud(t):
    """(tekst, põhjus) — põhjus ≠ None → leht välja."""
    if V_LOETAMATU.search(t):
        return None, "loetamatu […]"
    if V_LAIENDUS.search(t):
        return None, "laiendus sõna(xx)"
    t = V_KRIIPS.sub("", t)
    t = V_ARVATAV.sub(r"\1", t)
    t = re.sub(r"^ +| +$", "", re.sub(r"  +", " ", t), flags=re.M)
    if re.search(r"[\[\]{}]", t):
        return None, "paaritu sulg"
    return t, None


# Transkribeerija jättis <ann> sisse teksti, mida pildil EI OLE (vana automaattranskriptsioon, templi „tõlgendus“);
# märkus ütleb seda ise → leht välja (kasutaja leid 07.12, kkrxpe lk 1). 6hivis: rootsi plokk „den 18. april 1682“
# viitab eelmise lehe märkusele, kahtlane.
ANN_POLE_PILDIL = re.compile(r"(ei ole|pole) siin kirjas|automaattranskribeering|AI interpretatsioon", re.I)
KAHTLASED_LEHED = {"6hivis"}

O_VIGA = re.compile(r"\w*(?:vōi|ōpeta|pōh|lōp|sōna|tōu|ōig|kōik|mōis|pōlv|nōu|sōja|vōtt|ōhtu|mōtt|lōun|kōne|mōj|sōit|tōes|mōist)\w*", re.I)


def meta(w):
    try:
        return json.load(open(w / "_metadata.json", encoding="utf-8"))
    except Exception:
        return None


def on_kasikiri(m):
    t = m.get("type")
    if isinstance(t, dict):
        return t.get("id") == "Q87167"
    return isinstance(t, str) and ("käsikiri" in t.lower() or "manuscript" in t.lower())


def margendid_maha(t, stat):
    def f(m):
        if m.group(1).lower() in LUBATUD:
            return m.group(0)
        stat[m.group(1).lower()] += 1
        return ""
    return MARGEND.sub(f, t)


def main():
    stat, valja, margst, makr = Counter(), Counter(), Counter(), Counter()
    read = []
    nahtud_tekstid = {}
    for w in sorted(p for p in RAW.iterdir() if p.is_dir() and not p.name.startswith((".", "_")) and p.name != "config"):
        m = meta(w)
        if not m or not on_kasikiri(m):
            continue
        wid = m.get("id") or m.get("work_id") or w.name.rsplit("-", 1)[-1]
        kogud = m.get("collections") or []
        if wid in OMA_ALLIKAS:
            valja[f"oma allikas: {OMA_ALLIKAS[wid]}"] += 1; continue
        if VENNASTE and VENNASTE_KOGU not in kogud:
            continue
        if any(k in VALJA_KOGUD for k in kogud):
            valja["kogu rahvusarhiiv-gt (ra_et holdout)"] += 1; continue
        valvur = any(str(k).strip().lower() in VALVURIGA_KEELED for k in (m.get("languages") or []))
        for j in sorted(w.glob("*.json")):
            if j.name.startswith("_"):
                continue
            try:
                lehe_json = json.load(open(j, encoding="utf-8"))
                if lehe_json.get("status") not in STAATUSED:
                    continue
            except Exception:
                continue
            mark = [x.get("comment", "") for x in lehe_json.get("text_annotations") or []]
            if any(ANN_POLE_PILDIL.search(c) for c in mark) or j.stem.rsplit("-", 1)[-1] in KAHTLASED_LEHED:
                stat["välja: <ann> tekst pole pildil"] += 1
                print(f"  välja (ann pole pildil): {w.name}/{j.stem}"); continue
            txt, jpg = j.with_suffix(".txt"), j.with_suffix(".jpg")
            if not jpg.exists() or not txt.exists():
                stat["pilt/tekst puudub"] += 1; continue
            t = txt.read_text(encoding="utf-8").strip()
            if not t:
                stat["tühi tekst (märkimata tühi leht?)"] += 1; continue
            if O_VIGA.search(unicodedata.normalize("NFC", t)):
                stat["välja: õ→ō VUTT-i andmeviga"] += 1
                print(f"  välja (õ→ō): {w.name}/{j.stem}: {O_VIGA.findall(unicodedata.normalize('NFC', t))[:3]}"); continue
            norm = re.sub(r"<[^>]+>", "", t).strip().strip("[](){}. ").lower()
            if t == EMPTY_PAGE_MARKER:
                t = EMPTY_PAGE_MARKER; stat["tühi leht"] += 1
            elif norm in TYHI_VARIANDID or EMPTY_PAGE_MARKER.lower() in norm:
                stat["tühja märgendi vale vorm/segu — VUTT-is parandada"] += 1
                print(f"  välja (tühi-märgend): {w.name}/{j.stem}: {t[:50]!r}"); continue
            else:
                t = vutt_kurrendiks(t)
                if VENNASTE:
                    n_k, n_a = len(V_KRIIPS.findall(t)), len(V_ARVATAV.findall(t))
                    t, pohjus = vennaste_sulud(t)
                    if pohjus:
                        stat[f"välja: {pohjus}"] += 1; continue
                    stat["{läbikriipsutus} eemaldatud"] += n_k; stat["[arvatav] sulud maha"] += n_a
                # õ lehel = eesti tekst, ka kui teose `languages` seda ei ütle (eestlaste kirjad) → tilde jääb
                if not valvur and not re.search("[õÕ]", unicodedata.normalize("NFC", t)):   # ka lagundatud o+U+0303
                    t = puhasta(t, makr)
                elif not valvur:
                    stat["makron vahele (õ lehel)"] += 1
                t = margendid_maha(t, margst).strip()
                if not t:
                    stat["tühi pärast teisendust"] += 1; continue
            nimi = f"{re.sub(r'[^0-9A-Za-z_-]', '_', w.name)[:60]}__{jpg.name}"
            # sama leht kahe eri fotona (kkrxpe lk 4/5, märkus „sama, mis lk 5“) → üks; muidu holdout↔treening leke
            votit = re.sub(r"\s+", " ", t).strip()
            if t != EMPTY_PAGE_MARKER and votit in nahtud_tekstid:
                stat["välja: sama tekst teisel lehel"] += 1
                print(f"  välja (sama tekst kui {nahtud_tekstid[votit]}): {w.name}/{j.stem}"); continue
            nahtud_tekstid[votit] = j.stem
            read.append((jpg, nimi, t, w.name))
            stat["lehti"] += 1
    teosed = Counter(r[3] for r in read)
    print(f"snapshot: {RAW}")
    print(f"lehti {len(read)} / teoseid {len(teosed)}; " + ", ".join(f"{k} {v}" for k, v in stat.items() if k != "lehti"))
    print("välja jäetud teosed:", dict(valja))
    print("maha võetud märgendid:", dict(margst) or "—", "| makron:", {k: v for k, v in makr.items() if v} or "—")
    for t, n in teosed.most_common():
        print(f"  {n:4} {t[:80]}")
    if KUIV:
        return
    if VALJA.exists():
        sys.exit(f"{VALJA} on olemas — nimeta ümber või kustuta enne käsitsi")
    (VALJA / "images").mkdir(parents=True)
    with open(VALJA / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f); wr.writerow(["failinimi", "transkriptsioon", "allikas"])
        for jpg, nimi, t, _ in read:
            shutil.copy2(jpg, VALJA / "images" / nimi)
            wr.writerow([f"images/{nimi}", t, ALLIKAS])
    ho = []
    if HOLDOUT_N:
        import random
        doks = sorted({r[3] for r in read}); random.Random(3407).shuffle(doks)
        for d in doks:
            dl = [r[1] for r in read if r[3] == d]
            if len(ho) >= HOLDOUT_N:
                break
            if len(ho) + len(dl) <= 2 * HOLDOUT_N:
                ho += dl
    (VALJA / "holdout.txt").write_text(f"# {ALLIKAS}: " + ("terved dokumendid, seed 3407\n" if ho else
                                       "holdout puudub (väike allikas, kõik treeningusse; SEIS §3.4n)\n")
                                       + "".join(n + "\n" for n in ho))
    print(f"holdout {len(ho)} lk")
    (VALJA / "SOURCE.txt").write_text(f"raw_dir: {RAW}\nlehti: {len(read)}\nteoseid: {len(teosed)}\n"
                                      f"skript: scripts/build_vutt_kasikiri.py\n")
    print(f"valmis: {VALJA}")


if __name__ == "__main__":
    main()
