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
"""
import csv, json, re, shutil, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kurrent_kuju import vutt_kurrendiks   # noqa: E402
from lyhend_makron_trukk import puhasta    # noqa: E402
from prompt import EMPTY_PAGE_MARKER       # noqa: E402

ALLIKAS = "vutt_kasikiri"
VALJA = Path("data/vutt_kasikiri")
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
    for w in sorted(p for p in RAW.iterdir() if p.is_dir() and not p.name.startswith((".", "_")) and p.name != "config"):
        m = meta(w)
        if not m or not on_kasikiri(m):
            continue
        wid = m.get("id") or m.get("work_id") or w.name.rsplit("-", 1)[-1]
        kogud = m.get("collections") or []
        if wid in OMA_ALLIKAS:
            valja[f"oma allikas: {OMA_ALLIKAS[wid]}"] += 1; continue
        if any(k in VALJA_KOGUD for k in kogud):
            valja["kogu rahvusarhiiv-gt (ra_et holdout)"] += 1; continue
        valvur = any(str(k).strip().lower() in VALVURIGA_KEELED for k in (m.get("languages") or []))
        for j in sorted(w.glob("*.json")):
            if j.name.startswith("_"):
                continue
            try:
                if json.load(open(j, encoding="utf-8")).get("status") != "Valmis":
                    continue
            except Exception:
                continue
            txt, jpg = j.with_suffix(".txt"), j.with_suffix(".jpg")
            if not jpg.exists() or not txt.exists():
                stat["pilt/tekst puudub"] += 1; continue
            t = txt.read_text(encoding="utf-8").strip()
            if not t:
                stat["tühi tekst (märkimata tühi leht?)"] += 1; continue
            norm = re.sub(r"<[^>]+>", "", t).strip().strip("[](){}. ").lower()
            if t == EMPTY_PAGE_MARKER:
                t = EMPTY_PAGE_MARKER; stat["tühi leht"] += 1
            elif norm in TYHI_VARIANDID or EMPTY_PAGE_MARKER.lower() in norm:
                stat["tühja märgendi vale vorm/segu — VUTT-is parandada"] += 1
                print(f"  välja (tühi-märgend): {w.name}/{j.stem}: {t[:50]!r}"); continue
            else:
                t = vutt_kurrendiks(t)
                if not valvur:
                    t = puhasta(t, makr)
                t = margendid_maha(t, margst).strip()
                if not t:
                    stat["tühi pärast teisendust"] += 1; continue
            nimi = f"{re.sub(r'[^0-9A-Za-z_-]', '_', w.name)[:60]}__{jpg.name}"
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
    (VALJA / "holdout.txt").write_text("# vutt_kasikiri: holdout puudub (väike allikas, kõik treeningusse; SEIS §3.4n)\n")
    (VALJA / "SOURCE.txt").write_text(f"raw_dir: {RAW}\nlehti: {len(read)}\nteoseid: {len(teosed)}\n"
                                      f"skript: scripts/build_vutt_kasikiri.py\n")
    print(f"valmis: {VALJA}")


if __name__ == "__main__":
    main()
