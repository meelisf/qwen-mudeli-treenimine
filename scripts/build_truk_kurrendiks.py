#!/usr/bin/env python3
"""Trükilehed käsikirjamudeli treeningusse → allikas `truk_vutt` (v8, 07.12.2026; SEIS §3.4l, §3.4n etapp 2b).

Mõte (kasutaja 22.11): käsikirjamudel õpib ka varauusaegset trükki → segalehed (trükitud vorm käsitsi täidetuna,
käsitsi märkustega trükis). Trükimudel jääb puutumata.

Allikas: `data/vutt/metadata.csv` (trüki markup-andmestik, snapshot 02.11, 1 836 lk) — SAMA, millel on treenitud
tootmise trükimudel; seda faili ei muudeta.
Valik (seed 3407): KÕIK fraktuuri-enamusega lehed + antiikva-lehed kuni SIHT kokku, teose kaupa ühtlaselt
(lagi teose kohta, ülejääk jagatakse ümber) → ükski teos ei domineeri. Välja: kreeka-enamusega lehed,
`<noodid>`-lehed (Freilingshausen), tühjad. Trüki holdout (data/vutt/holdout.txt, 20 lk) tuleb KAASA ja läheb
selle allika holdout.txt-sse — see on käsikirjamudeli trükieval (§3.4l mõõtmine p 2), mitte treening.

Teisendus kurrendi kujule (§3.4l): <pb/> maha; rea lõpu - / ⸗ / = tähe järel → ¬; kõik märgendid peale
<m> <fw> maha, sisu jääb (<f> <i> <b> <catch> <sig> <rh> <fn> <hi>); <fw> jääb (trükis sulgudes lehenumber
„(26)" — juhis: täht-tähelt). Ühine yhtlusta (ſ → s, täitekriips) ja fw_kuju rakenduvad build_kurrent_v8-s.
Makron on trükiandmestikus juba tehtud (build_vutt_dataset → puhasta).

  venv/bin/python scripts/build_truk_kurrendiks.py --kuiv
  venv/bin/python scripts/build_truk_kurrendiks.py          # → data/truk_kurrendiks (sümlink /data/datasets alla)
"""
import csv, os, random, re, sys
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(10 ** 9)
ALLIKAS = "truk_vutt"
LAHE = Path("data/vutt")
VALJA = Path("data/truk_kurrendiks")
SIHT = 1000
SEED = 3407
LUBATUD = {"m", "fw"}
MARGEND = re.compile(r"</?([a-zA-Z]+)\d*\b[^>]*?/?>")
KUIV = "--kuiv" in sys.argv


def tahed(t):
    return [c for c in re.sub(r"<[^>]+>", "", t) if c.isalpha()]


def fraktuuri_osa(t):
    """Tähtede osa <f>-i sees (märgendid ei pesastu ega ületa rida, ADR 0077)."""
    k = len(tahed(t))
    f = sum(len(tahed(x)) for x in re.findall(r"<f>(.*?)</f>", t, re.S))
    return f / k if k else 0.0


def kreeka_osa(t):
    h = tahed(t)
    return sum(1 for c in h if "Ͱ" <= c <= "Ͽ" or "ἀ" <= c <= "῿") / len(h) if h else 0.0


def kurrendiks(t):
    t = re.sub(r"<pb\s*/>", "", t)
    t = MARGEND.sub(lambda m: m.group(0) if m.group(1).lower() in LUBATUD else "", t)
    t = re.sub(r"(?<=\w)[-⸗=]$", "¬", t, flags=re.M)
    t = re.sub(r"[ \t]+$", "", t, flags=re.M)
    return re.sub(r"\n{2,}", "\n", t).strip("\n")


def main():
    read = list(csv.DictReader(open(LAHE / "metadata.csv", encoding="utf-8")))
    ho = {l.strip() for l in open(LAHE / "holdout.txt", encoding="utf-8") if l.strip() and not l.startswith("#")}
    stat = Counter()
    frakt, antiq, hold = [], [], []
    for r in read:
        t, n = r["transkriptsioon"], os.path.basename(r["failinimi"])
        if "<noodid" in t:
            stat["noodid välja"] += 1; continue
        if kreeka_osa(t) > 0.5:
            stat["kreeka-enamus välja"] += 1; continue
        if len(tahed(t)) == 0:
            stat["tühi välja"] += 1; continue
        if n in ho:
            hold.append(r); continue
        (frakt if fraktuuri_osa(t) > 0.5 else antiq).append(r)
    rnd = random.Random(SEED)
    teos = defaultdict(list)
    for r in antiq:
        teos[os.path.basename(r["failinimi"]).split("__")[0]].append(r)
    for v in teos.values():
        rnd.shuffle(v)
    vaja = max(0, SIHT - len(frakt) - len(hold))
    # ühtlane lagi: tõsta lage, kuni valik täis (väikesed teosed annavad kõik, suured lae jagu)
    lagi = 0
    while sum(min(len(v), lagi) for v in teos.values()) < min(vaja, len(antiq)):
        lagi += 1
    valik_a = [r for v in teos.values() for r in v[:lagi]]
    rnd.shuffle(valik_a)
    valik_a = valik_a[:vaja]
    valik = frakt + valik_a + hold
    print(f"lähe {len(read)}: fraktuur {len(frakt)} (kõik), antiikva {len(valik_a)}/{len(antiq)} "
          f"(lagi {lagi}/teos, {len(teos)} teost), holdout {len(hold)}; " + ", ".join(f"{k} {v}" for k, v in stat.items()))
    yle = Counter(os.path.basename(r["failinimi"]).split("__")[0] for r in valik)
    print("suurimad teosed valikus:", yle.most_common(5))
    out = [(r, kurrendiks(r["transkriptsioon"])) for r in valik]
    margid = Counter(m.group(1) for _, t in out for m in MARGEND.finditer(t))
    print("alles märgendid:", dict(margid), "| ¬ ridu:", sum(t.count("¬") for _, t in out))
    if KUIV:
        r, t = out[0]; print("--- näide", r["failinimi"][-60:], "\n" + t[:400])
        return
    if VALJA.exists() and any(VALJA.iterdir()):
        sys.exit(f"{VALJA} ei ole tühi — nimeta ümber või kustuta enne käsitsi")
    (VALJA / "images").mkdir(parents=True, exist_ok=True)
    with open(VALJA / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["failinimi", "transkriptsioon", "allikas"])
        for r, t in out:
            n = os.path.basename(r["failinimi"])
            os.link(os.path.realpath(LAHE / r["failinimi"]), VALJA / "images" / n)
            w.writerow([f"images/{n}", t, ALLIKAS])
    (VALJA / "holdout.txt").write_text("# truk_vutt holdout = trüki holdout data/vutt/holdout.txt (käsikirjamudeli trükieval, §3.4l)\n"
                                       + "".join(os.path.basename(r["failinimi"]) + "\n" for r in hold))
    (VALJA / "SOURCE.txt").write_text(f"lähe: {LAHE}/metadata.csv ({open(LAHE / 'SOURCE.txt').readline().strip()})\n"
                                      f"lehti: {len(out)} (fraktuur {len(frakt)}, antiikva {len(valik_a)}, holdout {len(hold)})\n"
                                      f"seed {SEED}, skript scripts/build_truk_kurrendiks.py\n")
    print(f"valmis: {VALJA}")


if __name__ == "__main__":
    main()
